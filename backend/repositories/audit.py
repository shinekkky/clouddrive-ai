"""Audit log persistence."""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend.core.ids import new_id
from backend.models.audit import AuditLog


def audit(
    db: Session,
    user_id: str,
    action: str,
    resource_type: str | None = None,
    resource_id: str | None = None,
    before: dict | None = None,
    after: dict | None = None,
) -> AuditLog:
    entry = AuditLog(
        id=new_id("a_"),
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        before=before,
        after=after,
    )
    db.add(entry)
    db.commit()
    return entry
