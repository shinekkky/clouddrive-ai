"""File & folder endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import get_current_user_id
from backend.models.enums import FileStatus, FileType
from backend.schemas.file import (
    FileFilters,
    FileListResponse,
    FileOut,
    FileUpdate,
    FolderOut,
    StorageOverview,
    UploadResult,
)
from backend.services import file_service

router = APIRouter(prefix="/files", tags=["files"])


@router.post("/upload", response_model=UploadResult, status_code=status.HTTP_201_CREATED)
def upload(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> UploadResult:
    content = file.file.read()
    from backend.core.config import settings

    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"文件超过 {settings.max_upload_bytes // (1024*1024)}MB 限制")
    return file_service.upload_file(
        db,
        user_id,
        file.filename or "unnamed",
        content,
        file.content_type or "application/octet-stream",
    )


@router.get("", response_model=FileListResponse)
def list_files(
    file_type: FileType | None = Query(default=None),
    folder_id: str | None = Query(default=None),
    is_favorite: bool | None = Query(default=None),
    query: str | None = Query(default=None),
    status: FileStatus = Query(default=FileStatus.ACTIVE),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> FileListResponse:
    filters = FileFilters(
        file_type=file_type,
        folder_id=folder_id,
        is_favorite=is_favorite,
        query=query,
        status=status,
    )
    return file_service.list_files(db, user_id, filters, page, page_size)


@router.get("/recent", response_model=FileListResponse)
def recent_files(
    scope: str = Query(default="used", pattern="^(used|uploaded)$"),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> FileListResponse:
    from sqlalchemy import select

    from backend.models.file import File

    stmt = select(File).where(File.user_id == user_id, File.status == FileStatus.ACTIVE.value)
    if scope == "used":
        stmt = stmt.order_by(File.last_accessed_at.desc().nullslast())
    else:
        stmt = stmt.order_by(File.created_at.desc())
    files = list(db.scalars(stmt.limit(page_size)).all())
    return FileListResponse(items=[FileOut.model_validate(f) for f in files], total=len(files), page=1, page_size=page_size)


@router.get("/{file_id}", response_model=FileOut)
def get_file(
    file_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> FileOut:
    return FileOut.model_validate(file_service.get_file(db, user_id, file_id))


@router.patch("/{file_id}", response_model=FileOut)
def update_file(
    file_id: str,
    update: FileUpdate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> FileOut:
    return FileOut.model_validate(file_service.update_file(db, user_id, file_id, update))


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file(
    file_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> None:
    file_service.delete_file(db, user_id, file_id)


@router.get("/{file_id}/download")
def download_file(
    file_id: str,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> Response:
    from urllib.parse import quote

    f = file_service.get_file(db, user_id, file_id)
    file_service.touch_accessed(db, f)
    from backend.services import event_service

    event_service.record_event(db, user_id, "file_opened", {"file_id": file_id}, page="files")
    content = file_service.read_content(f)
    # RFC 5987 encoding so non-ASCII (e.g. Chinese) filenames work.
    disposition = f"attachment; filename*=UTF-8''{quote(f.name)}"
    return Response(content=content, media_type=f.mime_type, headers={"Content-Disposition": disposition})


folders_router = APIRouter(prefix="/folders", tags=["folders"])


@folders_router.get("", response_model=list[FolderOut])
def list_folders(
    db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> list[FolderOut]:
    return file_service.list_folders(db, user_id)


@folders_router.post("", response_model=FolderOut, status_code=status.HTTP_201_CREATED)
def create_folder(
    name: str,
    parent_id: str | None = None,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> FolderOut:
    from backend.schemas.file import FolderOut as FO

    folder = file_service.create_folder(db, user_id, name, parent_id)
    return FO.model_validate(folder)


storage_router = APIRouter(prefix="/users/me", tags=["users"])


@storage_router.get("/storage", response_model=StorageOverview)
def storage_overview(
    db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)
) -> StorageOverview:
    return file_service.storage_overview(db, user_id)
