"""Recommendation persistence."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.recommendation import Recommendation


def create_recommendation(db: Session, rec: Recommendation) -> Recommendation:
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def list_recent(db: Session, user_id: str, limit: int = 50) -> list[Recommendation]:
    return list(
        db.scalars(
            select(Recommendation)
            .where(Recommendation.user_id == user_id)
            .order_by(Recommendation.created_at.desc())
            .limit(limit)
        ).all()
    )
