"""Organization (tidy-up) endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import get_current_user_id
from backend.schemas.organization import (
    OrganizationConfirmRequest,
    OrganizationConfirmResponse,
    OrganizationSuggestionsResponse,
    OrganizationUndoRequest,
    OrganizationUndoResponse,
)
from backend.services import organization_service

router = APIRouter(prefix="/organization", tags=["organization"])


@router.get("/suggestions", response_model=OrganizationSuggestionsResponse)
def suggestions(
    db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> OrganizationSuggestionsResponse:
    return organization_service.suggestions(db, user_id)


@router.post("/confirm", response_model=OrganizationConfirmResponse)
def confirm(
    request: OrganizationConfirmRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> OrganizationConfirmResponse:
    return organization_service.confirm(db, user_id, request)


@router.post("/undo", response_model=OrganizationUndoResponse)
def undo(
    request: OrganizationUndoRequest,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> OrganizationUndoResponse:
    return organization_service.undo(db, user_id, request)
