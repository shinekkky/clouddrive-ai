"""Single-file summarization (chunked summarize + merge, content-hash staleness)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.ids import new_id
from backend.models.assistant_extra import FileSummary
from backend.models.file import File, FileChunk
from backend.services import event_service, llm_service

_JSON_PROMPT = "只输出 JSON：{\"summary\": 摘要, \"key_points\": [要点], \"conclusions\": [结论], \"time_points\": [时间节点], \"entities\": [人物/组织/项目], \"todos\": [待办]}（无则空数组）"


def _summarize_chunk_text(llm, text: str, instruction: str) -> dict:
    return llm.generate_json(
        [{"role": "user", "content": f"{instruction}\n\n文本：\n{text[:6000]}"}],
        system=_JSON_PROMPT,
        max_tokens=900,
    )


def _merge_summaries(llm, partials: list[dict]) -> dict:
    parts = "\n".join(f"- {p.get('summary', '')}" for p in partials)
    return llm.generate_json(
        [{"role": "user", "content": f"将以下分块摘要合并为一份完整摘要：\n{parts[:6000]}"}],
        system=_JSON_PROMPT,
        max_tokens=900,
    )


def summarize_file(db: Session, user_id: str, file_id: str) -> dict:
    llm = llm_service.get_llm()
    file = db.get(File, file_id)
    if file is None or file.user_id != user_id:
        return {"status": "not_found"}
    if llm is None:
        return {"status": "unavailable", "summary": None, "reason": "LLM 未配置"}

    # Reuse an up-to-date summary when content is unchanged.
    existing = db.scalar(
        select(FileSummary).where(FileSummary.file_id == file_id, FileSummary.is_current.is_(True))
    )
    if existing and existing.content_hash == file.checksum:
        return {"status": "cached", "summary": existing.summary, "key_points": existing.key_points}

    chunks = list(db.scalars(select(FileChunk).where(FileChunk.file_id == file_id).order_by(FileChunk.chunk_index)).all())
    texts = [c.text for c in chunks]
    if not texts:
        return {"status": "empty", "summary": None, "reason": "文件无可解析文本"}

    try:
        # Chunked summarize (groups of 5) then merge.
        group_size = 5
        partials = []
        for i in range(0, len(texts), group_size):
            group_text = "\n".join(texts[i : i + group_size])
            partials.append(_summarize_chunk_text(llm, group_text, "概括以下文本的核心内容与关键信息"))
        result = _merge_summaries(llm, partials) if len(partials) > 1 else partials[0]
    except Exception as exc:  # noqa: BLE001
        return {"status": "error", "summary": None, "reason": str(exc)}

    # Mark previous summaries stale.
    for s in db.scalars(select(FileSummary).where(FileSummary.file_id == file_id, FileSummary.is_current.is_(True))).all():
        s.is_current = False

    summary = FileSummary(
        id=new_id("fs_"),
        file_id=file_id,
        content_hash=file.checksum or "",
        summary=result.get("summary", ""),
        key_points=result.get("key_points", []),
        model_name=llm.model,
        model_version=llm.model,
        chunk_range={"start": 0, "end": len(texts) - 1},
        is_current=True,
    )
    db.add(summary)
    db.commit()
    event_service.record_event(db, user_id, "assistant.summary.generated", {"file_id": file_id})
    event_service.record_event(db, user_id, "file_summary_generated", {"file_id": file_id})
    return {"status": "generated", "summary": summary.summary, "key_points": summary.key_points}
