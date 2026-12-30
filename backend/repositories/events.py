"""User event persistence."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.event import UserEvent


def add_event(db: Session, event: UserEvent) -> UserEvent:
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def add_events(db: Session, events: list[UserEvent]) -> int:
    db.add_all(events)
    db.commit()
    return len(events)


def count_by_name(db: Session, user_id: str, name: str, since: datetime | None = None) -> int:
    stmt = select(func.count()).select_from(UserEvent).where(
        UserEvent.user_id == user_id, UserEvent.event_name == name
    )
    if since is not None:
        stmt = stmt.where(UserEvent.occurred_at >= since)
    return db.scalar(stmt) or 0


def count_all(db: Session, user_id: str, since: datetime | None = None) -> int:
    stmt = select(func.count()).select_from(UserEvent).where(UserEvent.user_id == user_id)
    if since is not None:
        stmt = stmt.where(UserEvent.occurred_at >= since)
    return db.scalar(stmt) or 0


def counts_by_name(db: Session, user_id: str) -> dict[str, int]:
    rows = db.execute(
        select(UserEvent.event_name, func.count())
        .where(UserEvent.user_id == user_id)
        .group_by(UserEvent.event_name)
    ).all()
    return {r[0]: r[1] for r in rows}


def distinct_users(db: Session) -> int:
    return db.scalar(select(func.count(func.distinct(UserEvent.user_id)))) or 0


def now() -> datetime:
    return datetime.now(timezone.utc)
