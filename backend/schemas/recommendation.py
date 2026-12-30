"""Recommendation API contracts."""

from __future__ import annotations

from pydantic import BaseModel, Field

from backend.core.status import FeatureStatus
from backend.models.enums import RecommendationType
from backend.schemas.file import FileOut


class RecommendationItem(BaseModel):
    id: str
    file: FileOut
    recommendation_type: RecommendationType
    score: float
    reason: str | None = None


class RecommendationResponse(BaseModel):
    status: FeatureStatus
    items: list[RecommendationItem]
    note: str | None = None


class RecommendationFeedbackRequest(BaseModel):
    recommendation_id: str
    feedback: str = Field(pattern="^(clicked|hidden|relevant|not_relevant)$")
    comment: str | None = None
