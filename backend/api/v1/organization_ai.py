"""AI organization endpoints: classification / tags / similarity / suggestions."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import get_current_user_id
from backend.models.file import File
from backend.schemas.organization_ai import (
    ClassificationListResponse,
    ClassificationOut,
    ClassifyRequest,
    SetClassificationStatusRequest,
    SimilarityGroupOut,
    SuggestionOut,
    TagOut,
)
from backend.services import (
    classification_service,
    similarity_service,
    suggestion_service,
    tag_service,
)

router = APIRouter(prefix="/organization", tags=["organization-ai"])


@router.post("/classify", response_model=ClassificationListResponse)
def classify(
    req: ClassifyRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> ClassificationListResponse:
    if req.file_ids:
        files = [db.get(File, fid) for fid in req.file_ids]
        files = [f for f in files if f is not None and f.user_id == user_id]
    else:
        already = {c.file_id for c in classification_service.list_classifications(db, user_id)}
        files = list(db.scalars(select(File).where(File.user_id == user_id, File.status == "active")).all())
        files = [f for f in files if f.id not in already]
    results = [classification_service.classify_file(db, user_id, f) for f in files]
    return ClassificationListResponse(items=[ClassificationOut.model_validate(r) for r in results])


@router.get("/classifications", response_model=ClassificationListResponse)
def list_classifications(
    db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> ClassificationListResponse:
    items = classification_service.list_classifications(db, user_id)
    return ClassificationListResponse(items=[ClassificationOut.model_validate(c) for c in items])


@router.post("/classifications/{classification_id}/status", response_model=ClassificationOut)
def set_classification_status(
    classification_id: str,
    req: SetClassificationStatusRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> ClassificationOut:
    cls = classification_service.set_status(db, user_id, classification_id, req.status)
    if cls is None:
        raise HTTPException(404, "Classification not found")
    return ClassificationOut.model_validate(cls)


@router.get("/tags", response_model=list[TagOut])
def list_tags(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> list[TagOut]:
    return [TagOut.model_validate(t) for t in tag_service.list_tags(db, user_id)]


@router.post("/files/{file_id}/tags/extract", response_model=list[TagOut])
def extract_tags(
    file_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> list[TagOut]:
    f = db.get(File, file_id)
    if f is None or f.user_id != user_id:
        raise HTTPException(404, "File not found")
    return [TagOut.model_validate(t) for t in tag_service.extract_and_attach(db, user_id, f)]


@router.post("/files/{file_id}/tags", response_model=TagOut)
def add_tag(
    file_id: str,
    name: str,
    tag_type: str = "keyword",
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> TagOut:
    f = db.get(File, file_id)
    if f is None or f.user_id != user_id:
        raise HTTPException(404, "File not found")
    return TagOut.model_validate(tag_service.add_user_tag(db, user_id, f, name, tag_type))


@router.delete("/files/{file_id}/tags/{tag_id}", status_code=204)
def remove_tag(
    file_id: str, tag_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> None:
    tag_service.remove_tag(db, user_id, file_id, tag_id)


@router.get("/similarity", response_model=list[SimilarityGroupOut])
def list_similarity(
    group_type: str | None = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> list[SimilarityGroupOut]:
    groups = similarity_service.list_groups(db, user_id, group_type)
    if not groups:
        groups = sum(similarity_service.detect_all(db, user_id).values(), [])
        groups = similarity_service.list_groups(db, user_id, group_type)
    return [SimilarityGroupOut.model_validate(g) for g in groups]


@router.post("/similarity/detect", response_model=dict)
def detect_similarity(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> dict:
    result = similarity_service.detect_all(db, user_id)
    return {k: len(v) for k, v in result.items()}


@router.get("/ai-suggestions", response_model=list[SuggestionOut])
def list_ai_suggestions(
    status: str | None = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> list[SuggestionOut]:
    suggestion_service.generate_suggestions(db, user_id)
    return [SuggestionOut.model_validate(s) for s in suggestion_service.list_suggestions(db, user_id, status)]


@router.post("/ai-suggestions/{suggestion_id}/execute", response_model=dict)
def execute_suggestion(
    suggestion_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> dict:
    op = suggestion_service.execute(db, user_id, suggestion_id)
    return {"status": "executed", "operation_id": op.id if op else None}


@router.post("/ai-suggestions/{suggestion_id}/reject", response_model=dict)
def reject_suggestion(
    suggestion_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> dict:
    suggestion_service.reject(db, user_id, suggestion_id)
    return {"status": "rejected"}


@router.post("/undo", response_model=dict)
def undo(
    operation_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> dict:
    suggestion_service.undo(db, user_id, operation_id)
    return {"status": "undone"}


@router.get("/history", response_model=list)
def history(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> list:
    ops = suggestion_service.operation_history(db, user_id)
    return [{"id": o.id, "operation_type": o.operation_type, "status": o.status, "created_at": o.created_at} for o in ops]
