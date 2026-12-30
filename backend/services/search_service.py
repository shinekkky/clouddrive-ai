"""Search orchestration.

Loads the user's filtered corpus from the DB, adapts it to plain `SearchDoc`s,
and delegates to `retrieval.pipeline.retrieve` — the same code path the offline
benchmark uses, so there is exactly one search system.

Strategies: bm25 / vector / hybrid / rrf / reranker (all real; degrade honestly
when the embedding model or reranker is unavailable).
"""

from __future__ import annotations

from time import perf_counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import repositories
from backend.core.ids import new_id
from backend.core.status import FeatureStatus
from backend.models.enums import FileStatus, QueryType, SearchStrategy
from backend.models.file import File, FileChunk
from backend.models.search import SearchLog, SearchResult
from backend.models.tag import FileTag, Tag
from backend.schemas.file import FileOut
from backend.schemas.search import (
    SearchFeedbackRequest,
    SearchFilters,
    SearchHistoryItem,
    SearchHistoryResponse,
    SearchHit,
    SearchRequest,
    SearchResponse,
)
from backend.services import embedding_service, event_service, reranker_service
from query_understanding.expansion import expand as expand_query
from query_understanding.parser import parse_query
from retrieval.pipeline import SearchChunk, SearchDoc, RetrievedHit, retrieve

_SOURCE_LABELS = {
    "page": lambda p: f"第{p}页",
    "sheet": lambda p: f"Sheet {p}",
    "slide": lambda p: f"第{p}张幻灯片",
    "document": lambda p: "正文",
    "text": lambda p: "正文",
}


def search(db: Session, user_id: str, request: SearchRequest) -> SearchResponse:
    t0 = perf_counter()

    intent = parse_query(request.query)
    query_text = intent.normalized_query

    # Query expansion (synonyms / CN-EN / abbreviations), traceable and never
    # applied to exact-filename queries.
    expansion_terms: list[str] = [] if intent.query_type == "exact_filename" else expand_query(query_text)
    retrieval_query = query_text if not expansion_terms else f"{query_text} {' '.join(expansion_terms)}"

    files = _filtered_files(db, user_id, request.filters, intent)
    chunks_by_file: dict[str, list[FileChunk]] = {}
    for c in _chunks_for(db, [f.id for f in files]):
        chunks_by_file.setdefault(c.file_id, []).append(c)

    docs = [
        SearchDoc(
            file_id=f.id,
            name=f.name,
            chunks=[
                SearchChunk(
                    chunk_index=c.chunk_index,
                    text=c.text,
                    embedding=c.embedding,
                    source=c.source,
                    source_position=c.source_position,
                )
                for c in chunks_by_file.get(f.id, [])
            ],
        )
        for f in files
    ]

    embed = embedding_service.get_provider()
    reranker = reranker_service.get_reranker() if request.strategy == SearchStrategy.RERANKER else None
    result = retrieve(retrieval_query, docs, request.strategy.value, embed=embed, reranker=reranker)

    total = len(result.hits)
    page_items = result.hits[(request.page - 1) * request.page_size : request.page * request.page_size]

    file_map = {f.id: f for f in files}
    hits: list[SearchHit] = []
    rank = 0
    for h in page_items:
        f = file_map.get(h.file_id)
        if f is None:
            continue
        rank += 1
        hits.append(_to_hit(h, f, rank, request.strategy))

    latency = int((perf_counter() - t0) * 1000)
    log = _persist_search_log(db, user_id, request, total, latency, result.timings)
    _persist_results(db, log.id, page_items, request.strategy.value)

    event_service.record_event(
        db, user_id, "search_performed",
        {"query": request.query, "strategy": request.strategy.value, "result_count": total, "latency_ms": latency},
        page="search",
    )
    if total == 0:
        event_service.record_event(db, user_id, "search_zero_result", {"query": request.query}, page="search")

    note = result.note
    if request.query_type == QueryType.NATURAL_LANGUAGE:
        note = (note + " " if note else "") + "自然语言查询已按规则解析意图，未调用 LLM。"

    return SearchResponse(
        query=request.query,
        normalized_query=query_text,
        intent={
            "query_type": intent.query_type,
            "file_type": intent.file_type.value if intent.file_type else None,
            "time_constraint": intent.time_constraint,
            "folder_constraint": intent.folder_constraint,
            "expanded_terms": expansion_terms,
        },
        strategy=request.strategy,
        status=FeatureStatus.IMPLEMENTED,
        total=total,
        hits=hits,
        latency_ms=latency,
        timings=result.timings,
        search_log_id=log.id,
        note=note,
    )


def _to_hit(h: RetrievedHit, file: File, rank: int, strategy: SearchStrategy) -> SearchHit:
    explanation = "文件名匹配" if h.hit_type == "name" else f"内容匹配（{'+'.join(h.sources)}）"
    source_label = None
    if h.source:
        fn = _SOURCE_LABELS.get(h.source)
        source_label = fn(h.source_position) if fn else None
    return SearchHit(
        file=FileOut.model_validate(file),
        score=round(h.score, 4),
        hit_type=h.hit_type,
        snippet=h.snippet,
        source_label=source_label,
        source_position=h.source_position,
        rank=rank,
        relevance_explanation=explanation,
        rerank_score=round(h.rerank_score, 4) if h.rerank_score is not None else None,
    )


def history(db: Session, user_id: str, limit: int = 20) -> SearchHistoryResponse:
    logs = repositories.search.recent_history(db, user_id, limit)
    return SearchHistoryResponse(
        items=[
            SearchHistoryItem(
                id=l.id,
                query=l.query,
                query_type=QueryType(l.query_type),
                strategy=SearchStrategy(l.strategy),
                result_count=l.result_count,
                zero_result=l.zero_result,
                created_at=l.created_at,
            )
            for l in logs
        ]
    )


def feedback(db: Session, user_id: str, req: SearchFeedbackRequest) -> dict:
    from backend.models.feedback import UserFeedback

    repositories.feedback.add_feedback(
        db,
        UserFeedback(
            id=new_id("fb_"),
            user_id=user_id,
            feedback_type="search",
            target_type="file" if req.file_id else "search",
            target_id=req.file_id or req.search_log_id,
            rating=req.rating,
            comment=req.comment,
        ),
    )
    event_service.record_event(
        db, user_id, "search_feedback", {"search_log_id": req.search_log_id, "rating": req.rating}
    )
    return {"status": "recorded"}


def _filtered_files(db: Session, user_id: str, filters: SearchFilters | None, intent) -> list[File]:
    stmt = select(File).where(File.user_id == user_id, File.status == FileStatus.ACTIVE.value)
    file_types = filters.file_types if (filters and filters.file_types) else None
    if intent.file_type and not file_types:
        file_types = [intent.file_type]
    if file_types:
        stmt = stmt.where(File.file_type.in_([t.value for t in file_types]))
    if filters:
        if filters.folder_id is not None:
            stmt = stmt.where(File.folder_id == filters.folder_id)
        if filters.created_after is not None:
            stmt = stmt.where(File.created_at >= filters.created_after)
        if filters.created_before is not None:
            stmt = stmt.where(File.created_at <= filters.created_before)
    files = list(db.scalars(stmt).all())

    if filters and filters.tags:
        tag_file_ids = set(
            db.scalars(
                select(FileTag.file_id)
                .join(Tag, Tag.id == FileTag.tag_id)
                .where(Tag.user_id == user_id, Tag.name.in_(filters.tags))
            ).all()
        )
        files = [f for f in files if f.id in tag_file_ids]
    return files


def _chunks_for(db: Session, file_ids: list[str]) -> list[FileChunk]:
    if not file_ids:
        return []
    return list(db.scalars(select(FileChunk).where(FileChunk.file_id.in_(file_ids))).all())


def _persist_search_log(
    db: Session, user_id: str, request: SearchRequest, total: int, latency: int, timings: dict
) -> SearchLog:
    return repositories.search.create_search_log(
        db,
        SearchLog(
            id=new_id("s_"),
            user_id=user_id,
            query=request.query,
            query_type=request.query_type.value,
            strategy=request.strategy.value,
            filters=(request.filters.model_dump() if request.filters else None) or {},
            result_count=total,
            zero_result=total == 0,
            latency_ms=latency,
        ),
    )


def _persist_results(db: Session, search_log_id: str, items: list[RetrievedHit], strategy: str) -> None:
    results = [
        SearchResult(
            id=new_id("r_"),
            search_log_id=search_log_id,
            file_id=h.file_id,
            rank_position=rank,
            score=h.score,
            strategy=strategy,
            hit_type=h.hit_type,
            hit_snippet=h.snippet,
        )
        for rank, h in enumerate(items, start=1)
    ]
    if results:
        repositories.search.add_search_results(db, results)
