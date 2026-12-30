"""Schemas for AI organization (classification / tags / similarity / suggestions)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ClassificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    file_id: str
    category: str
    subcategory: str | None = None
    labels: list | None = None
    confidence: float
    source: str
    reason: str | None = None
    status: str
    model_version: str
    created_at: datetime


class ClassificationListResponse(BaseModel):
    items: list[ClassificationOut]


class TagOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    tag_type: str
    is_ai_generated: bool
    color: str | None = None


class SimilarityGroupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    group_type: str
    file_ids: list
    score: float | None = None
    reason: str | None = None
    confidence: float
    status: str


class SuggestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    file_id: str | None = None
    suggestion_type: str
    suggested_action: str
    reason: str | None = None
    confidence: float
    status: str
    created_at: datetime


class ClassifyRequest(BaseModel):
    file_ids: list[str] = Field(default_factory=list)


class SetClassificationStatusRequest(BaseModel):
    status: str = Field(pattern="^(accepted|rejected)$")


class ExecuteSuggestionRequest(BaseModel):
    suggestion_id: str


class UndoRequest(BaseModel):
    operation_id: str
