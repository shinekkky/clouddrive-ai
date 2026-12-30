"""Shared schema primitives: pagination, status envelopes."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel

from backend.core.status import FeatureStatus

T = TypeVar("T")


class Page(BaseModel):
    page: int = 1
    page_size: int = 20


class Paginated(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class FeatureStatusOut(BaseModel):
    feature: str
    status: FeatureStatus
    note: str | None = None


class HealthOut(BaseModel):
    status: str
    database: str
    version: str
