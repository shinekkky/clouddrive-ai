from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base
from backend.models.enums import QueryType, SearchStrategy
from backend.models.user import utcnow


class SearchLog(Base):
    __tablename__ = "search_logs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    query: Mapped[str] = mapped_column(Text)
    query_type: Mapped[str] = mapped_column(String(32), default=QueryType.KEYWORD.value)
    strategy: Mapped[str] = mapped_column(String(32), default=SearchStrategy.BM25.value)
    filters: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result_count: Mapped[int] = mapped_column(Integer, default=0)
    zero_result: Mapped[bool] = mapped_column(Boolean, default=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SearchResult(Base):
    __tablename__ = "search_results"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    search_log_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("search_logs.id"), index=True
    )
    file_id: Mapped[str] = mapped_column(String(64), ForeignKey("files.id"), index=True)
    rank_position: Mapped[int] = mapped_column(Integer)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    strategy: Mapped[str] = mapped_column(String(32), default=SearchStrategy.BM25.value)
    hit_type: Mapped[str] = mapped_column(String(16), default="content")  # name|content|tag
    hit_snippet: Mapped[str | None] = mapped_column(Text, nullable=True)
    clicked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
