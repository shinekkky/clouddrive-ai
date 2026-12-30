"""Analytics endpoints (admin web layout)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import get_current_user_id
from backend.schemas.analytics import (
    FeedbackAnalysisResponse,
    FileTypePerformanceResponse,
    OverviewResponse,
    QueryTypeResponse,
    RecommendationFunnelResponse,
    SearchFunnelResponse,
    SearchTermsResponse,
    StrategyComparisonResponse,
    ZeroResultResponse,
)
from backend.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=OverviewResponse)
def overview(
    period: str = Query(default="7d"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> OverviewResponse:
    return analytics_service.overview(db, user_id, period)


@router.get("/search-funnel", response_model=SearchFunnelResponse)
def search_funnel(
    db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> SearchFunnelResponse:
    return analytics_service.search_funnel(db, user_id)


@router.get("/recommendation", response_model=RecommendationFunnelResponse)
def recommendation_funnel(
    db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> RecommendationFunnelResponse:
    return analytics_service.recommendation_funnel(db, user_id)


@router.get("/search-terms", response_model=SearchTermsResponse)
def search_terms(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> SearchTermsResponse:
    return analytics_service.search_terms(db, user_id, limit)


@router.get("/zero-result", response_model=ZeroResultResponse)
def zero_result(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> ZeroResultResponse:
    return analytics_service.zero_result(db, user_id, limit)


@router.get("/strategy-comparison", response_model=StrategyComparisonResponse)
def strategy_comparison(
    db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> StrategyComparisonResponse:
    return analytics_service.strategy_comparison(db, user_id)


@router.get("/file-types", response_model=FileTypePerformanceResponse)
def file_type_performance(
    db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> FileTypePerformanceResponse:
    return analytics_service.file_type_performance(db, user_id)


@router.get("/query-types", response_model=QueryTypeResponse)
def query_type_analysis(
    db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> QueryTypeResponse:
    return analytics_service.query_type_analysis(db, user_id)


@router.get("/feedback", response_model=FeedbackAnalysisResponse)
def feedback_analysis(
    db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> FeedbackAnalysisResponse:
    return analytics_service.feedback_analysis(db, user_id)


@router.get("/ai-metrics", response_model=dict)
def ai_metrics(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> dict:
    return analytics_service.ai_metrics(db, user_id)


@router.get("/product-metrics", response_model=dict)
def product_metrics(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> dict:
    return analytics_service.product_metrics(db, user_id)
