from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base
from backend.models.enums import FeedbackType
from backend.models.user import utcnow


class UserFeedback(Base):
    """Generic feedback sink for search, recommendations, assistant and organization."""

    __tablename__ = "user_feedback"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    feedback_type: Mapped[str] = mapped_column(String(32), default=FeedbackType.SEARCH.value)
    target_type: Mapped[str | None] = mapped_column(String(32), nullable=True)  # file|tag|...
    target_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)  # -1 | 0 | 1
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
