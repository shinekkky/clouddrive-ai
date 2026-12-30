"""Aggregate API router."""

from __future__ import annotations

from fastapi import APIRouter

from backend.api.v1 import (
    analytics,
    assistant,
    evaluation,
    events,
    files,
    home,
    organization,
    organization_ai,
    recommendation,
    search,
    status,
)

api_router = APIRouter()

# Root-level endpoints: /health, /status
api_router.include_router(status.router)

# /api/...
api_router.include_router(home.router, prefix="/api")
api_router.include_router(files.router, prefix="/api")
api_router.include_router(files.folders_router, prefix="/api")
api_router.include_router(files.storage_router, prefix="/api")
api_router.include_router(search.router, prefix="/api")
api_router.include_router(organization.router, prefix="/api")
api_router.include_router(organization_ai.router, prefix="/api")
api_router.include_router(recommendation.router, prefix="/api")
api_router.include_router(assistant.router, prefix="/api")
api_router.include_router(events.router, prefix="/api")
api_router.include_router(analytics.router, prefix="/api")
api_router.include_router(evaluation.router, prefix="/api")
