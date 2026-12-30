"""Tidy-up suggestion generation + execution (reuses Round-1 undo engine)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.ids import new_id
from backend.models.enums import FileStatus, OrgOperationStatus, OrgOperationType
from backend.models.file import File, Folder
from backend.models.organization import (
    ClassificationResult,
    OrganizationOperation,
    OrganizationSuggestion,
    SimilarityGroup,
)
from backend.models.tag import FileTag
from backend.services import event_service, file_service, similarity_service


def generate_suggestions(db: Session, user_id: str) -> list[OrganizationSuggestion]:
    # De-duplicate by (file_id, type).
    existing = {
        (s.file_id, s.suggestion_type)
        for s in db.scalars(select(OrganizationSuggestion).where(OrganizationSuggestion.user_id == user_id)).all()
    }
    created: list[OrganizationSuggestion] = []

    def add(file_id, s_type, action, reason, conf, payload=None):
        if (file_id, s_type) in existing:
            return
        s = OrganizationSuggestion(
            id=new_id("os_"), user_id=user_id, file_id=file_id,
            suggestion_type=s_type, suggested_action=action, reason=reason,
            confidence=conf, payload=payload,
        )
        db.add(s)
        created.append(s)

    files = list(db.scalars(select(File).where(File.user_id == user_id, File.status == FileStatus.ACTIVE.value)).all())

    # 1. Classification suggestions (move into category folder).
    for f in files:
        cls = db.scalar(select(ClassificationResult).where(ClassificationResult.file_id == f.id).order_by(ClassificationResult.created_at.desc()))
        if cls and cls.category and f.folder_id is None:
            add(f.id, "classify", f"移动到「{cls.category}」文件夹", f"{cls.source} 分类为 {cls.category}/{cls.subcategory or ''}", cls.confidence, {"category": cls.category, "source": cls.source})

    # 2. Duplicate / version suggestions.
    for g in similarity_service.list_groups(db, user_id):
        if g.group_type == "duplicate" and len(g.file_ids) >= 2:
            keep, *remove = g.file_ids
            add(g.file_ids[0], "duplicate", f"保留 1 个，删除 {len(remove)} 个重复文件", g.reason, g.confidence, {"keep_id": keep, "remove_ids": remove})
        elif g.group_type == "version" and len(g.file_ids) >= 2:
            add(g.file_ids[0], "version", "标记版本组，保留最新版本", g.reason, g.confidence, {"file_ids": g.file_ids, "group_id": g.id})

    # 3. Archive long-unused files.
    threshold = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=90)
    for f in files:
        if f.last_accessed_at is None or f.last_accessed_at < threshold:
            add(f.id, "archive", "归档长期未使用的文件", "超过 90 天未访问", 0.6, {"folder": "归档"})

    db.commit()
    return created


def list_suggestions(db: Session, user_id: str, status: str | None = None) -> list[OrganizationSuggestion]:
    stmt = select(OrganizationSuggestion).where(OrganizationSuggestion.user_id == user_id)
    if status:
        stmt = stmt.where(OrganizationSuggestion.status == status)
    return list(db.scalars(stmt.order_by(OrganizationSuggestion.created_at.desc())).all())


def reject(db: Session, user_id: str, suggestion_id: str) -> None:
    s = db.get(OrganizationSuggestion, suggestion_id)
    if s and s.user_id == user_id:
        s.status = "rejected"
        db.commit()
        event_service.record_event(db, user_id, "organization.suggestion.rejected", {"suggestion_id": suggestion_id})


def execute(db: Session, user_id: str, suggestion_id: str) -> OrganizationOperation | None:
    s = db.get(OrganizationSuggestion, suggestion_id)
    if s is None or s.user_id != user_id:
        return None

    op = None
    if s.suggestion_type == "classify":
        f = db.get(File, s.file_id)
        if f:
            before = f.folder_id
            folder = file_service.get_or_create_folder(db, user_id, s.payload.get("category", "其他"))
            f.folder_id = folder.id
            db.commit()
            op = OrganizationOperation(
                id=new_id("org_"), user_id=user_id, operation_type=OrgOperationType.CLASSIFY.value,
                targets={"file_id": f.id}, payload={"before_folder_id": before, "after_folder_id": folder.id},
                status=OrgOperationStatus.APPLIED.value, applied_at=datetime.now(timezone.utc),
            )
            db.add(op)
    elif s.suggestion_type == "duplicate":
        remove_ids = s.payload.get("remove_ids", [])
        for fid in remove_ids:
            f = db.get(File, fid)
            if f:
                f.status = FileStatus.TRASHED.value
        db.commit()
        op = OrganizationOperation(
            id=new_id("org_"), user_id=user_id, operation_type=OrgOperationType.DELETE_DUPLICATE.value,
            targets={"removed_file_ids": remove_ids}, payload={"keep_id": s.payload.get("keep_id")},
            status=OrgOperationStatus.APPLIED.value, applied_at=datetime.now(timezone.utc),
        )
        db.add(op)
    elif s.suggestion_type == "archive":
        f = db.get(File, s.file_id)
        if f:
            before = f.folder_id
            folder = file_service.get_or_create_folder(db, user_id, s.payload.get("folder", "归档"))
            f.folder_id = folder.id
            db.commit()
            op = OrganizationOperation(
                id=new_id("org_"), user_id=user_id, operation_type=OrgOperationType.CLASSIFY.value,
                targets={"file_id": f.id}, payload={"before_folder_id": before, "after_folder_id": folder.id},
                status=OrgOperationStatus.APPLIED.value, applied_at=datetime.now(timezone.utc),
            )
            db.add(op)
    elif s.suggestion_type == "version":
        g = db.get(SimilarityGroup, s.payload.get("group_id"))
        if g:
            g.status = "confirmed"
        db.commit()

    if op is not None:
        s.status = "executed"
        db.commit()
        event_service.record_event(db, user_id, "organization.action.executed", {"suggestion_id": suggestion_id, "operation_id": op.id})
        return op
    s.status = "executed"
    db.commit()
    event_service.record_event(db, user_id, "organization.action.executed", {"suggestion_id": suggestion_id})
    return None


def undo(db: Session, user_id: str, operation_id: str) -> None:
    from backend.services import organization_service

    op = db.get(OrganizationOperation, operation_id)
    if op is None or op.user_id != user_id:
        return
    if op.operation_type == OrgOperationType.CLASSIFY.value:
        file_id = (op.targets or {}).get("file_id")
        before = (op.payload or {}).get("before_folder_id")
        f = db.get(File, file_id)
        if f:
            f.folder_id = before
    elif op.operation_type == OrgOperationType.DELETE_DUPLICATE.value:
        for fid in (op.targets or {}).get("removed_file_ids", []):
            f = db.get(File, fid)
            if f:
                f.status = FileStatus.ACTIVE.value
    op.status = OrgOperationStatus.UNDONE.value
    op.undone_at = datetime.now(timezone.utc)
    db.commit()
    event_service.record_event(db, user_id, "organization.action.undone", {"operation_id": operation_id})


def operation_history(db: Session, user_id: str) -> list[OrganizationOperation]:
    return list(
        db.scalars(select(OrganizationOperation).where(OrganizationOperation.user_id == user_id).order_by(OrganizationOperation.created_at.desc())).all()
    )
