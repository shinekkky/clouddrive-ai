"""Repository layer — thin data-access functions over SQLAlchemy.

Services orchestrate; repositories query. All repositories scope by user_id to
enforce data isolation at the data layer.
"""

from backend.repositories import (
    audit,
    events,
    feedback,
    files,
    organization,
    recommendations,
    search,
)

__all__ = [
    "audit",
    "events",
    "feedback",
    "files",
    "organization",
    "recommendations",
    "search",
]
