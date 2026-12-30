"""Product-event ingestion contract (analytics data source)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EventIn(BaseModel):
    event_name: str = Field(min_length=1, max_length=128)
    event_properties: dict | None = None
    session_id: str | None = None
    page: str | None = None
    occurred_at: datetime | None = None


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_name: str
    event_properties: dict | None = None
    session_id: str | None = None
    page: str | None = None
    occurred_at: datetime


class EventBatchIn(BaseModel):
    events: list[EventIn] = Field(min_length=1, max_length=500)


class EventBatchOut(BaseModel):
    accepted: int
