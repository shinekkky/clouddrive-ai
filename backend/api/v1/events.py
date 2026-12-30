"""Product-event endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import get_current_user_id
from backend.schemas.event import EventBatchIn, EventBatchOut, EventIn, EventOut
from backend.services import event_service

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventOut)
def ingest_event(
    payload: EventIn,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> EventOut:
    return event_service.ingest_event(db, user_id, payload)


@router.post("/batch", response_model=EventBatchOut)
def ingest_batch(
    payload: EventBatchIn,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> EventBatchOut:
    return event_service.ingest_batch(db, user_id, payload)
