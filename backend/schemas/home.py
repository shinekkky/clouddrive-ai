"""Home page composed payload."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from backend.core.status import FeatureStatus
from backend.schemas.file import FileOut, StorageOverview


class ActivityItem(BaseModel):
    id: str
    event_name: str
    page: str | None = None
    occurred_at: datetime


class AiDiscovery(BaseModel):
    status: FeatureStatus
    note: str


class HomeOverview(BaseModel):
    storage: StorageOverview
    recent_files: list[FileOut]  # recently used
    recent_uploads: list[FileOut]  # recently uploaded
    recent_activity: list[ActivityItem]
    ai_discovery: AiDiscovery
