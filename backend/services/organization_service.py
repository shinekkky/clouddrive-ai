"""Organization (tidy-up) orchestration.

Rule-based classification and checksum duplicate detection are real. Suggestions
are stateless (encoded ids); confirm/undo persist `OrganizationOperation` rows
as the audit + undo trail.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from backend import repositories
from backend.core.ids import new_id
from backend.core.status import FeatureStatus
from backend.models.enums import (
    FileStatus,
    OrgOperationStatus,
    OrgOperationType,
)
from backend.models.organization import ClassificationResult, OrganizationOperation
from backend.schemas.organization import (
    OrganizationConfirmRequest,
    OrganizationConfirmResponse,
    OrganizationSuggestionsResponse,
    OrganizationSuggestion,
    OrganizationUndoRequest,
    OrganizationUndoResponse,
)
from backend.services import event_service, file_service
from organization.classification.classifier import classify
from organization.duplicate_detection.duplicate_detector import FileRecord, find_duplicates


def suggestions(db: Session, user_id: str) -> OrganizationSuggestionsResponse:
    out: list[OrganizationSuggestion] = []

    already = repositories.organization.existing_classifications(db, user_id)
    for f in repositories.files.files_needing_classification(db, user_id):
        if f.id in already:
            continue
        cls = classify(f.name, f.mime_type)
        out.append(
            OrganizationSuggestion(
                id=f"classify:{f.id}",
                type=OrgOperationType.CLASSIFY,
                title=f"将「{f.name}」归档到 {cls.category}",
                description=f"根据文件类型规则建议归档（{cls.source}）。",
                confidence=cls.confidence,
                targets=[f.id],
                preview={"category": cls.category, "source": cls.source},
            )
        )

    records = [
        FileRecord(id=f.id, checksum=f.checksum, size_bytes=f.size_bytes)
        for f in repositories.files.files_with_checksum(db, user_id)
    ]
    for group in find_duplicates(records):
        out.append(
            OrganizationSuggestion(
                id=f"duplicate:{group.checksum}",
                type=OrgOperationType.DELETE_DUPLICATE,
                title=f"发现 {len(group.file_ids)} 个内容相同的重复文件",
                description="按内容哈希检测到重复文件，建议保留最早的一个并移入回收站。",
                confidence=1.0,
                targets=group.file_ids,
                preview={"checksum": group.checksum},
            )
        )

    event_service.record_event(db, user_id, "org_suggestion_shown", {"count": len(out)})
    return OrganizationSuggestionsResponse(
        status=FeatureStatus.IMPLEMENTED,
        suggestions=out,
        note="自动标签与摘要尚未实现；当前为规则分类与重复检测基线。",
    )


def confirm(db: Session, user_id: str, req: OrganizationConfirmRequest) -> OrganizationConfirmResponse:
    applied: list[str] = []
    for sid in req.suggestion_ids:
        op = _apply_suggestion(db, user_id, sid)
        if op is not None:
            applied.append(op.id)
    event_service.record_event(db, user_id, "org_suggestion_accepted", {"count": len(applied)})
    return OrganizationConfirmResponse(
        operation_ids=applied, applied=len(applied), status=OrgOperationStatus.APPLIED
    )


def undo(db: Session, user_id: str, req: OrganizationUndoRequest) -> OrganizationUndoResponse:
    op = repositories.organization.get_operation(db, user_id, req.operation_id)
    if op is None:
        from fastapi import HTTPException

        raise HTTPException(404, "Operation not found")

    if op.operation_type == OrgOperationType.CLASSIFY.value:
        file_id = (op.targets or {}).get("file_id")
        before = (op.payload or {}).get("before_folder_id")
        file = repositories.files.get_file(db, user_id, file_id) if file_id else None
        if file is not None:
            repositories.files.update_file(db, file, folder_id=before)
    elif op.operation_type == OrgOperationType.DELETE_DUPLICATE.value:
        removed = (op.targets or {}).get("removed_file_ids", [])
        for fid in removed:
            file = repositories.files.get_file(db, user_id, fid)
            if file is not None:
                repositories.files.update_file(db, file, status=FileStatus.ACTIVE.value)

    op = repositories.organization.update_operation(
        db, op, status=OrgOperationStatus.UNDONE.value, undone_at=datetime.now(timezone.utc)
    )
    event_service.record_event(db, user_id, "org_undo", {"operation_id": op.id})
    return OrganizationUndoResponse(operation_id=op.id, status=OrgOperationStatus.UNDONE)


def _apply_suggestion(db: Session, user_id: str, sid: str) -> OrganizationOperation | None:
    if sid.startswith("classify:"):
        return _apply_classify(db, user_id, sid[len("classify:") :])
    if sid.startswith("duplicate:"):
        return _apply_duplicate(db, user_id, sid[len("duplicate:") :])
    return None


def _apply_classify(db: Session, user_id: str, file_id: str) -> OrganizationOperation | None:
    file = repositories.files.get_file(db, user_id, file_id)
    if file is None:
        return None
    cls = classify(file.name, file.mime_type)
    folder = file_service.get_or_create_folder(db, user_id, cls.category)
    before = file.folder_id
    repositories.files.update_file(db, file, folder_id=folder.id)
    repositories.organization.create_classification(
        db,
        ClassificationResult(
            id=new_id("cl_"),
            file_id=file_id,
            category=cls.category,
            confidence=cls.confidence,
            model_version=cls.source,
        ),
    )
    op = OrganizationOperation(
        id=new_id("org_"),
        user_id=user_id,
        operation_type=OrgOperationType.CLASSIFY.value,
        targets={"file_id": file_id},
        payload={"before_folder_id": before, "after_folder_id": folder.id, "category": cls.category},
        status=OrgOperationStatus.APPLIED.value,
        applied_at=datetime.now(timezone.utc),
    )
    return repositories.organization.create_operation(db, op)


def _apply_duplicate(db: Session, user_id: str, checksum: str) -> OrganizationOperation | None:
    records = [
        FileRecord(id=f.id, checksum=f.checksum, size_bytes=f.size_bytes)
        for f in repositories.files.files_with_checksum(db, user_id)
    ]
    groups = [g for g in find_duplicates(records) if g.checksum == checksum]
    if not groups:
        return None
    group = groups[0]
    kept, *removed = group.file_ids
    for fid in removed:
        file = repositories.files.get_file(db, user_id, fid)
        if file is not None:
            repositories.files.update_file(db, file, status=FileStatus.TRASHED.value)
    op = OrganizationOperation(
        id=new_id("org_"),
        user_id=user_id,
        operation_type=OrgOperationType.DELETE_DUPLICATE.value,
        targets={"kept_file_id": kept, "removed_file_ids": removed},
        payload={"checksum": checksum},
        status=OrgOperationStatus.APPLIED.value,
        applied_at=datetime.now(timezone.utc),
    )
    return repositories.organization.create_operation(db, op)
