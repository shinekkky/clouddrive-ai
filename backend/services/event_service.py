"""Product-event ingestion."""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend import repositories
from backend.core.ids import new_id
from backend.models.event import UserEvent
from backend.schemas.event import EventBatchIn, EventBatchOut, EventIn, EventOut


def record_event(
    db: Session,
    user_id: str,
    event_name: str,
    properties: dict | None = None,
    session_id: str | None = None,
    page: str | None = None,
) -> UserEvent:
    event = UserEvent(
        id=new_id("e_"),
        user_id=user_id,
        event_name=event_name,
        event_properties=properties,
        session_id=session_id,
        page=page,
    )
    return repositories.events.add_event(db, event)


def ingest_event(db: Session, user_id: str, payload: EventIn) -> EventOut:
    event = record_event(
        db, user_id, payload.event_name, payload.event_properties, payload.session_id, payload.page
    )
    return EventOut.model_validate(event)


def ingest_batch(db: Session, user_id: str, payload: EventBatchIn) -> EventBatchOut:
    events = [
        UserEvent(
            id=new_id("e_"),
            user_id=user_id,
            event_name=e.event_name,
            event_properties=e.event_properties,
            session_id=e.session_id,
            page=e.page,
        )
        for e in payload.events
    ]
    accepted = repositories.events.add_events(db, events)
    return EventBatchOut(accepted=accepted)
