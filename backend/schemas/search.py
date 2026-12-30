"""Search API contracts.

`status` on the response is the honest capability indicator: a strategy that is
not implemented returns `status: "not_implemented"` (or 501) rather than a fake
result set.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from backend.core.status import FeatureStatus
from backend.models.enums import FileType, QueryType, SearchStrategy
from backend.schemas.file import FileOut


class SearchFilters(BaseModel):
    file_types: list[FileType] | None = None
    folder_id: str | None = None
    tags: list[str] | None = None
    created_after: datetime | None = None
    created_before: datetime | None = None


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    query_type: QueryType = QueryType.KEYWORD
    strategy: SearchStrategy = SearchStrategy.BM25
    filters: SearchFilters | None = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class SearchHit(BaseModel):
    file: FileOut
    score: float
    hit_type: str  # name | content | tag
    snippet: str | None = None
    source_label: str | None = None       # e.g. "第3页" / "Sheet 2" / "第1张幻灯片"
    source_position: int | None = None    # page/sheet/slide number
    rank: int | None = None               # 1-based position in the result list
    relevance_explanation: str | None = None
    rerank_score: float | None = None     # present when a reranker re-scored the hit


class SearchResponse(BaseModel):
    query: str
    normalized_query: str | None = None
    intent: dict | None = None
    strategy: SearchStrategy
    status: FeatureStatus
    total: int
    hits: list[SearchHit]
    latency_ms: int
    timings: dict[str, int] = {}
    search_log_id: str | None = None
    note: str | None = None


class SearchFeedbackRequest(BaseModel):
    search_log_id: str | None = None
    file_id: str | None = None
    rating: int = Field(ge=-1, le=1)  # -1 bad | 0 neutral | 1 good
    comment: str | None = None


class SearchHistoryItem(BaseModel):
    id: str
    query: str
    query_type: QueryType
    strategy: SearchStrategy
    result_count: int
    zero_result: bool
    created_at: datetime


class SearchHistoryResponse(BaseModel):
    items: list[SearchHistoryItem]
