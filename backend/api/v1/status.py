"""System status + capability matrix."""

from __future__ import annotations

from fastapi import APIRouter

from backend.core.capabilities import CAPABILITIES
from backend.schemas.common import FeatureStatusOut, HealthOut

router = APIRouter(tags=["status"])


@router.get("/health", response_model=HealthOut)
def health() -> HealthOut:
    return HealthOut(status="ok", database="connected", version="0.1.0")


@router.get("/status", response_model=list[FeatureStatusOut])
def status() -> list[FeatureStatusOut]:
    return CAPABILITIES
