"""User feedback persistence."""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend.models.feedback import UserFeedback


def add_feedback(db: Session, feedback: UserFeedback) -> UserFeedback:
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return feedback
