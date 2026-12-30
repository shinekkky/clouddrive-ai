"""Search endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import get_current_user_id
from backend.schemas.search import (
    SearchFeedbackRequest,
    SearchHistoryResponse,
    SearchRequest,
    SearchResponse,
)
from backend.services import search_service

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
def search(
    request: SearchRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> SearchResponse:
    return search_service.search(db, user_id, request)


@router.get("/history", response_model=SearchHistoryResponse)
def history(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> SearchHistoryResponse:
    return search_service.history(db, user_id, limit)


@router.post("/feedback")
def feedback(
    request: SearchFeedbackRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> dict:
    return search_service.feedback(db, user_id, request)
