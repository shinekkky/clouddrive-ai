"""Analytics API contracts (admin web layout)."""

from __future__ import annotations

from pydantic import BaseModel


class MetricPoint(BaseModel):
    name: str
    value: float
    unit: str | None = None
    period: str | None = None


class OverviewResponse(BaseModel):
    period: str
    active_users: int
    total_files: int
    total_searches: int
    total_events: int
    search_success_rate: float | None = None
    zero_result_rate: float | None = None
    recommendation_ctr: float | None = None
    ai_feature_usage: dict[str, int] = {}


class FunnelStage(BaseModel):
    stage: str
    count: int
    conversion_rate: float | None = None


class FunnelResponse(BaseModel):
    period: str
    stages: list[FunnelStage]


class SearchFunnelResponse(BaseModel):
    period: str
    stages: list[FunnelStage]


class RecommendationFunnelResponse(BaseModel):
    period: str
    stages: list[FunnelStage]


class TimeSeriesPoint(BaseModel):
    bucket: str
    value: float


class SearchTermsResponse(BaseModel):
    items: list[dict]


class ZeroResultResponse(BaseModel):
    items: list[dict]


class StrategyComparisonResponse(BaseModel):
    items: list[dict]


class FileTypePerformanceResponse(BaseModel):
    items: list[dict]


class QueryTypeResponse(BaseModel):
    items: list[dict]


class FeedbackAnalysisResponse(BaseModel):
    items: list[dict]
