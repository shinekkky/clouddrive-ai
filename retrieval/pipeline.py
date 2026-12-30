"""Pure retrieval pipeline — the single code path for search.

Both the backend search service (adapting DB rows) and the offline benchmark
(adapting the corpus) call `retrieve()`. This keeps one search system, not two.

Input is a list of `SearchDoc` (file name + chunks + optional embeddings).
Output is file-level `RetrievedHit`s with timing per stage.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter

from embedding.provider import EmbeddingProvider
from retrieval.fusion.rrf import RankedItem, reciprocal_rank_fusion
from retrieval.fusion.weighted import ScoredItem, weighted_fusion
from retrieval.keyword.bm25 import BM25Index, Doc
from retrieval.keyword.tokenizer import tokenize
from retrieval.reranking.reranker import Candidate, Reranker
from retrieval.vector.store import InMemoryVectorStore, VectorItem


@dataclass
class SearchChunk:
    chunk_index: int
    text: str
    embedding: list[float] | None = None
    source: str = "text"
    source_position: int = 1


@dataclass
class SearchDoc:
    file_id: str
    name: str
    chunks: list[SearchChunk] = field(default_factory=list)


@dataclass
class RetrievedHit:
    file_id: str
    score: float
    hit_type: str  # name | content
    snippet: str | None = None
    source: str | None = None
    source_position: int | None = None
    text: str | None = None          # chunk text (for rerank + snippet)
    sources: list[str] = field(default_factory=list)
    rerank_score: float | None = None
    rank_before: int | None = None
    rank_after: int | None = None


@dataclass
class RetrievalResult:
    hits: list[RetrievedHit]
    timings: dict[str, int]
    note: str | None = None


def retrieve(
    query: str,
    docs: list[SearchDoc],
    strategy: str,  # bm25 | vector | hybrid | rrf | reranker
    embed: EmbeddingProvider | None = None,
    reranker: Reranker | None = None,
    top_k: int = 500,
) -> RetrievalResult:
    timings: dict[str, int] = {}

    t = perf_counter()
    bm25 = _bm25_recall(query, docs, top_k)
    timings["bm25_ms"] = int((perf_counter() - t) * 1000)
    timings["bm25_candidates"] = len(bm25)

    t = perf_counter()
    vector = _vector_recall(query, docs, embed, top_k)
    timings["vector_ms"] = int((perf_counter() - t) * 1000)
    timings["vector_candidates"] = len(vector)

    note: str | None = None
    fused: list[RetrievedHit] = []

    if strategy == "bm25":
        fused = bm25
    elif strategy == "vector":
        if not vector:
            note = "向量检索不可用：无 Embedding 或未索引。"
        fused = vector
    elif strategy in ("hybrid", "rrf"):
        t = perf_counter()
        fused = _fuse(bm25, vector, method="weighted" if strategy == "hybrid" else "rrf")
        timings["fusion_ms"] = int((perf_counter() - t) * 1000)
        if not vector:
            note = "向量路暂无候选，仅返回关键词结果。"
    elif strategy == "reranker":
        t = perf_counter()
        base = _fuse(bm25, vector, method="rrf")
        fused = _rerank(query, base, reranker, top_k=50)
        timings["rerank_ms"] = int((perf_counter() - t) * 1000)
    else:
        fused = bm25

    return RetrievalResult(hits=fused, timings=timings, note=note)


def _bm25_recall(query: str, docs: list[SearchDoc], top_k: int) -> list[RetrievedHit]:
    if not docs:
        return []
    index = BM25Index()
    index.index([Doc(id=f"name:{d.file_id}", text=d.name) for d in docs])
    for d in docs:
        for c in d.chunks:
            index.index([Doc(id=f"chunk:{d.file_id}:{c.chunk_index}", text=c.text)])
    raw = index.search(query, top_k=top_k)

    name_scores: dict[str, float] = {}
    best_chunk: dict[str, tuple[float, SearchChunk]] = {}
    for h in raw:
        if h.doc_id.startswith("name:"):
            fid = h.doc_id[len("name:") :]
            name_scores[fid] = max(name_scores.get(fid, 0.0), h.score)
        elif h.doc_id.startswith("chunk:"):
            _, fid, idx = h.doc_id.split(":")
            chunk = _find_chunk(docs, fid, int(idx))
            if chunk is None:
                continue
            if fid not in best_chunk or h.score > best_chunk[fid][0]:
                best_chunk[fid] = (h.score, chunk)

    name_by_id = {d.file_id: d.name for d in docs}
    terms = tokenize(query)
    hits: list[RetrievedHit] = []
    for fid in set(name_scores) | set(best_chunk):
        name_s = name_scores.get(fid, 0.0)
        content_s, chunk = best_chunk.get(fid, (0.0, None))
        hit_type = "content" if chunk is not None else "name"
        hits.append(
            RetrievedHit(
                file_id=fid,
                score=max(name_s, content_s),
                hit_type=hit_type,
                snippet=_snippet(chunk.text, terms) if chunk else None,
                source=chunk.source if chunk else None,
                source_position=chunk.source_position if chunk else None,
                # Rerankers score text; filename hits get the filename as text.
                text=chunk.text if chunk is not None else name_by_id.get(fid),
                sources=["bm25"],
            )
        )
    hits.sort(key=lambda h: h.score, reverse=True)
    return hits


def _vector_recall(
    query: str, docs: list[SearchDoc], embed: EmbeddingProvider | None, top_k: int
) -> list[RetrievedHit]:
    if embed is None:
        return []
    chunks = [(d.file_id, c) for d in docs for c in d.chunks if c.embedding]
    if not chunks:
        return []
    q = embed.embed([query])
    if q is None:
        return []
    store = InMemoryVectorStore()
    for fid, c in chunks:
        store.upsert(VectorItem(id=f"{fid}:{c.chunk_index}", vector=c.embedding, metadata={}))
    vec_hits = store.search(q[0], top_k=top_k)

    chunk_by_key = {(fid, c.chunk_index): c for fid, c in chunks}
    best: dict[str, tuple[float, SearchChunk]] = {}
    for vh in vec_hits:
        fid, idx = vh.id.rsplit(":", 1)
        chunk = chunk_by_key.get((fid, int(idx)))
        if chunk is None:
            continue
        if fid not in best or vh.score > best[fid][0]:
            best[fid] = (vh.score, chunk)

    terms = tokenize(query)
    hits: list[RetrievedHit] = []
    for fid, (score, chunk) in best.items():
        hits.append(
            RetrievedHit(
                file_id=fid,
                score=score,
                hit_type="content",
                snippet=_snippet(chunk.text, terms),
                source=chunk.source,
                source_position=chunk.source_position,
                text=chunk.text,
                sources=["vector"],
            )
        )
    hits.sort(key=lambda h: h.score, reverse=True)
    return hits


def _fuse(bm25: list[RetrievedHit], vector: list[RetrievedHit], method: str) -> list[RetrievedHit]:
    detail: dict[str, RetrievedHit] = {}
    for h in bm25 + vector:
        if h.file_id not in detail:
            detail[h.file_id] = h
        elif h.snippet and not detail[h.file_id].snippet:
            detail[h.file_id] = h

    bm25_ids = {h.file_id for h in bm25}
    vec_ids = {h.file_id for h in vector}

    if method == "weighted":
        fused = weighted_fusion(
            [[ScoredItem(h.file_id, h.score) for h in bm25],
             [ScoredItem(h.file_id, h.score) for h in vector]],
            weights=[1.0, 1.0],
        )
    else:
        fused = reciprocal_rank_fusion(
            [
                [RankedItem(h.file_id, r) for r, h in enumerate(bm25, 1)],
                [RankedItem(h.file_id, r) for r, h in enumerate(vector, 1)],
            ]
        )

    out: list[RetrievedHit] = []
    for fid, score in fused:
        h = detail.get(fid)
        if h is None:
            continue
        h.score = score
        h.sources = sorted(
            (["bm25"] if fid in bm25_ids else []) + (["vector"] if fid in vec_ids else [])
        )
        out.append(h)
    return out


def _rerank(query: str, hits: list[RetrievedHit], reranker: Reranker | None, top_k: int) -> list[RetrievedHit]:
    if not hits:
        return []
    if reranker is None:
        return hits
    pool = hits[:top_k]
    result = reranker.rerank(
        query,
        [Candidate(doc_id=h.file_id, score=h.score, text=h.text or "") for h in pool],
        top_k=len(pool),
    )
    by_id = {h.file_id: h for h in pool}
    out: list[RetrievedHit] = []
    for rc in result.candidates:
        h = by_id.get(rc.doc_id)
        if h is None:
            continue
        h.rerank_score = rc.metadata.get("rerank_score")
        h.rank_before = rc.metadata.get("rank_before")
        h.rank_after = rc.metadata.get("rank_after")
        if h.rerank_score is not None:
            h.score = float(h.rerank_score)
        h.sources = list(dict.fromkeys(h.sources + ["reranker"]))
        out.append(h)
    out.sort(key=lambda h: h.rerank_score if h.rerank_score is not None else 0.0, reverse=True)
    out += hits[top_k:]
    return out


def _snippet(text: str | None, terms: list[str], width: int = 140) -> str | None:
    if not text:
        return None
    if not terms:
        return text[:width]
    low = text.lower()
    pos = -1
    for t in terms:
        p = low.find(t.lower())
        if p != -1:
            pos = p
            break
    if pos == -1:
        return text[:width]
    start = max(0, pos - width // 2)
    end = min(len(text), pos + width // 2)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(text) else ""
    return f"{prefix}{text[start:end]}{suffix}"


def _find_chunk(docs: list[SearchDoc], fid: str, idx: int) -> SearchChunk | None:
    for d in docs:
        if d.file_id == fid:
            for c in d.chunks:
                if c.chunk_index == idx:
                    return c
    return None
