"""Organization (AI tidy-up) API contracts."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from backend.core.status import FeatureStatus
from backend.models.enums import OrgOperationStatus, OrgOperationType


class OrganizationSuggestion(BaseModel):
    id: str
    type: OrgOperationType
    title: str
    description: str
    confidence: float | None = None
    targets: list[str] = Field(default_factory=list)  # file ids
    preview: dict | None = None


class OrganizationSuggestionsResponse(BaseModel):
    status: FeatureStatus
    suggestions: list[OrganizationSuggestion]
    note: str | None = None


class OrganizationConfirmRequest(BaseModel):
    suggestion_ids: list[str] = Field(min_length=1)


class OrganizationConfirmResponse(BaseModel):
    operation_ids: list[str]
    applied: int
    status: OrgOperationStatus


class OrganizationUndoRequest(BaseModel):
    operation_id: str


class OrganizationUndoResponse(BaseModel):
    operation_id: str
    status: OrgOperationStatus


class OrganizationHistoryItem(BaseModel):
    id: str
    operation_type: OrgOperationType
    status: OrgOperationStatus
    created_at: datetime
