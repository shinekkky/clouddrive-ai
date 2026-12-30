"""AI file Q&A — retrieval → LLM → cited answer → no-evidence refusal.

Reuses `retrieval.pipeline.retrieve` (the same search code path as search), then
ranks chunks by semantic similarity, passes numbered evidence to the LLM, and
validates every citation against real chunks. Never fabricates citations.
"""

from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.core.ids import new_id
from backend.models.assistant import AssistantMessage
from backend.models.assistant_extra import AssistantCitation
from backend.models.enums import FileStatus
from backend.models.file import File, FileChunk
from backend.services import embedding_service, event_service, llm_service
from retrieval.pipeline import SearchChunk, SearchDoc, retrieve

_CITE_RE = re.compile(r"\[(\d+)\]")

_SOURCE_LABELS = {
    "page": lambda p: f"第{p}页",
    "sheet": lambda p: f"Sheet {p}",
    "slide": lambda p: f"第{p}张幻灯片",
    "document": lambda p: "正文",
    "text": lambda p: "正文",
}


class NoEvidence(Exception):
    def __init__(self, reason: str):
        self.reason = reason


def _cosine(a, b) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


def _collect_chunks(db: Session, user_id: str, query: str, file_ids: list[str] | None) -> list[tuple[File, FileChunk, float]]:
    embed = embedding_service.get_provider()
    stmt = select(File).where(File.user_id == user_id, File.status == FileStatus.ACTIVE.value)
    if file_ids:
        stmt = stmt.where(File.id.in_(file_ids))
    files = list(db.scalars(stmt).all())
    if not files:
        return []

    chunks_by_file: dict[str, list[FileChunk]] = {}
    for c in db.scalars(select(FileChunk).where(FileChunk.file_id.in_([f.id for f in files]))).all():
        chunks_by_file.setdefault(c.file_id, []).append(c)

    docs = [
        SearchDoc(
            file_id=f.id, name=f.name,
            chunks=[SearchChunk(chunk_index=c.chunk_index, text=c.text, embedding=c.embedding, source=c.source, source_position=c.source_position) for c in chunks_by_file.get(f.id, [])],
        )
        for f in files
    ]
    result = retrieve(query, docs, "rrf", embed=embed, top_k=8)
    top_file_ids = [h.file_id for h in result.hits[:8]]

    qvec = embedding_service.embed_batch([query])
    qvec = qvec[0] if qvec else None

    scored: list[tuple[File, FileChunk, float]] = []
    file_map = {f.id: f for f in files}
    for fid in top_file_ids:
        f = file_map.get(fid)
        if f is None:
            continue
        for c in chunks_by_file.get(fid, []):
            score = _cosine(qvec, c.embedding) if (qvec and c.embedding) else 0.0
            scored.append((f, c, score))

    scored.sort(key=lambda t: t[2], reverse=True)
    return scored[: settings.assistant_context_chunks]


def _build_context(chunks: list[tuple[File, FileChunk, float]]) -> tuple[str, list[tuple[File, FileChunk]]]:
    parts: list[str] = []
    sources: list[tuple[File, FileChunk]] = []
    for i, (f, c, _score) in enumerate(chunks, start=1):
        label = _SOURCE_LABELS.get(c.source, lambda p: "正文")(c.source_position)
        parts.append(f"[{i}] 文件《{f.name}》（{label}）：\n{c.text}")
        sources.append((f, c))
    return "\n\n".join(parts), sources


def answer(db: Session, user_id: str, conversation_id: str, query: str, file_ids: list[str] | None = None) -> dict:
    llm = llm_service.get_llm()
    chunks = _collect_chunks(db, user_id, query, file_ids)

    # Evidence gate: nothing retrieved or all scores below threshold.
    if not chunks or max(c[2] for c in chunks) < settings.assistant_evidence_threshold:
        return _refuse(db, user_id, conversation_id, query, "未找到足够证据")

    if llm is None:
        return _refuse(db, user_id, conversation_id, query, "LLM 未配置")

    context, sources = _build_context(chunks)
    system = (
        "你是个人网盘文件助手。只依据下面提供的文件片段回答问题，绝不编造文件内容。"
        "每个结论用 [编号] 标注对应片段。如果证据不足以回答，明确说「证据不足」并不要编造。"
    )
    prompt = f"文件片段：\n{context}\n\n问题：{query}"
    try:
        raw = llm.generate([{"role": "user", "content": prompt}], system=system, max_tokens=1200)
    except Exception as exc:  # noqa: BLE001
        return _refuse(db, user_id, conversation_id, query, f"模型调用失败：{exc}")

    # Validate citations: only keep [n] that reference real sources.
    used = sorted({int(n) for n in _CITE_RE.findall(raw) if 1 <= int(n) <= len(sources)})
    has_explicit_evidence = bool(used) and ("证据不足" not in raw)

    if not has_explicit_evidence:
        return _refuse(db, user_id, conversation_id, query, "模型判定证据不足")

    # Persist assistant message + citations.
    message = AssistantMessage(
        id=new_id("m_"), conversation_id=conversation_id, role="assistant",
        content=raw, citations={"cited": used}, refused=False,
    )
    db.add(message)
    db.commit()

    citations = []
    for n in used:
        f, c = sources[n - 1]
        cit = AssistantCitation(
            id=new_id("ac_"), message_id=message.id, citation_number=n,
            file_id=f.id, chunk_id=c.id, file_name=f.name, chunk_index=c.chunk_index,
            source=c.source, source_position=c.source_position,
            snippet=c.text[:400], score=next((s for (ff, cc, s) in chunks if cc.id == c.id), None),
        )
        db.add(cit)
        citations.append(cit)
    db.commit()

    event_service.record_event(db, user_id, "assistant.answer.generated", {"conversation_id": conversation_id, "citations": len(citations)})
    return {"status": "answered", "message_id": message.id, "content": raw, "citations": [_citation_dict(c) for c in citations]}


def _refuse(db: Session, user_id: str, conversation_id: str, query: str, reason: str) -> dict:
    message = AssistantMessage(
        id=new_id("m_"), conversation_id=conversation_id, role="assistant",
        content=f"抱歉，我在你的文件中没有找到足够的证据来回答这个问题。（{reason}）",
        citations={}, refused=True,
    )
    db.add(message)
    db.commit()
    event_service.record_event(db, user_id, "assistant.answer.refused", {"reason": reason, "conversation_id": conversation_id})
    return {"status": "refused", "message_id": message.id, "content": message.content, "citations": [], "reason": reason}


def _citation_dict(c: AssistantCitation) -> dict:
    return {
        "citation_number": c.citation_number,
        "file_id": c.file_id,
        "file_name": c.file_name,
        "chunk_id": c.chunk_id,
        "chunk_index": c.chunk_index,
        "source": c.source,
        "source_position": c.source_position,
        "snippet": c.snippet,
        "score": c.score,
    }
