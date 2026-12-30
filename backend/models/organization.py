from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from backend.core.database import Base
from backend.models.enums import OrgOperationStatus, OrgOperationType
from backend.models.user import utcnow


class ClassificationResult(Base):
    """AI/rule/user file classification (multi-level, multi-label)."""

    __tablename__ = "classification_results"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    file_id: Mapped[str] = mapped_column(String(64), ForeignKey("files.id"), index=True)
    category: Mapped[str] = mapped_column(String(128))          # top-level category
    subcategory: Mapped[str | None] = mapped_column(String(128), nullable=True)
    labels: Mapped[list | None] = mapped_column(JSON, nullable=True)  # extra labels
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    source: Mapped[str] = mapped_column(String(16), default="rule")  # rule | ai | user
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending|accepted|rejected
    model_version: Mapped[str] = mapped_column(String(64), default="rule-baseline-v1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OrganizationOperation(Base):
    """Audit trail for every applied organization action (powers confirm/undo)."""

    __tablename__ = "organization_operations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    operation_type: Mapped[str] = mapped_column(String(32), default=OrgOperationType.CLASSIFY.value)
    targets: Mapped[list | dict] = mapped_column(JSON)
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(16), default=OrgOperationStatus.PENDING.value)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    undone_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OrganizationSuggestion(Base):
    """Pending tidy-up suggestion (before user confirm/execute)."""

    __tablename__ = "organization_suggestions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    file_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("files.id"), nullable=True)
    suggestion_type: Mapped[str] = mapped_column(String(32))   # classify|tag|move|duplicate|version|archive
    suggested_action: Mapped[str] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending|accepted|rejected|executed|undone
    payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SimilarityGroup(Base):
    """A detected duplicate / similar / version group of files."""

    __tablename__ = "similarity_groups"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    group_type: Mapped[str] = mapped_column(String(16), default="duplicate")  # duplicate|similar|version
    file_ids: Mapped[list] = mapped_column(JSON)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending|confirmed|dismissed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FileRelation(Base):
    """Pairwise relation between two files (similar / version)."""

    __tablename__ = "file_relations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.id"), index=True)
    file_a_id: Mapped[str] = mapped_column(String(64), ForeignKey("files.id"), index=True)
    file_b_id: Mapped[str] = mapped_column(String(64), ForeignKey("files.id"), index=True)
    relation_type: Mapped[str] = mapped_column(String(16), default="similar")  # similar|version
    score: Mapped[float] = mapped_column(Float, default=0.0)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
