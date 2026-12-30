"""Recommendation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import get_current_user_id
from backend.schemas.recommendation import (
    RecommendationFeedbackRequest,
    RecommendationResponse,
)
from backend.services import recommendation_service

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("", response_model=RecommendationResponse)
def get_recommendations(
    limit: int = Query(default=20, ge=1, le=50),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> RecommendationResponse:
    return recommendation_service.get_recommendations(db, user_id, limit)


@router.post("/feedback")
def feedback(
    request: RecommendationFeedbackRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    return recommendation_service.feedback(db, user_id, request)
