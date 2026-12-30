"""Organization operation & classification persistence."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.organization import ClassificationResult, OrganizationOperation


def create_operation(db: Session, op: OrganizationOperation) -> OrganizationOperation:
    db.add(op)
    db.commit()
    db.refresh(op)
    return op


def get_operation(db: Session, user_id: str, op_id: str) -> OrganizationOperation | None:
    return db.scalar(
        select(OrganizationOperation).where(
            OrganizationOperation.id == op_id, OrganizationOperation.user_id == user_id
        )
    )


def update_operation(db: Session, op: OrganizationOperation, **values) -> OrganizationOperation:
    for k, v in values.items():
        setattr(op, k, v)
    db.commit()
    db.refresh(op)
    return op


def create_classification(db: Session, cls: ClassificationResult) -> ClassificationResult:
    db.add(cls)
    db.commit()
    db.refresh(cls)
    return cls


def existing_classifications(db: Session, user_id: str) -> set[str]:
    """Return file ids that already have a classification result."""
    rows = db.execute(
        select(ClassificationResult.file_id).where(ClassificationResult.file_id.isnot(None))
    ).all()
    return {r[0] for r in rows}
