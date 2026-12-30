"""File & folder data access. Every query is user-scoped."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.enums import FileStatus, IndexStatus
from backend.models.file import File, Folder
from backend.schemas.file import FileFilters, StorageOverview


def list_files(
    db: Session,
    user_id: str,
    filters: FileFilters,
    page: int,
    page_size: int,
) -> tuple[list[File], int]:
    stmt = select(File).where(File.user_id == user_id)
    if filters.status is not None:
        stmt = stmt.where(File.status == filters.status.value)
    if filters.file_type is not None:
        stmt = stmt.where(File.file_type == filters.file_type.value)
    if filters.folder_id is not None:
        stmt = stmt.where(File.folder_id == filters.folder_id)
    if filters.is_favorite is not None:
        stmt = stmt.where(File.is_favorite == filters.is_favorite)
    if filters.query:
        stmt = stmt.where(File.name.ilike(f"%{filters.query}%"))

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(
        stmt.order_by(File.updated_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return list(items), total


def get_file(db: Session, user_id: str, file_id: str) -> File | None:
    return db.scalar(select(File).where(File.id == file_id, File.user_id == user_id))


def create_file(db: Session, file: File) -> File:
    db.add(file)
    db.commit()
    db.refresh(file)
    return file


def update_file(db: Session, file: File, **values) -> File:
    for k, v in values.items():
        setattr(file, k, v)
    db.commit()
    db.refresh(file)
    return file


def soft_delete_file(db: Session, file: File) -> File:
    from datetime import datetime, timezone

    file.status = FileStatus.DELETED.value
    file.deleted_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(file)
    return file


def list_folders(db: Session, user_id: str) -> list[Folder]:
    return list(
        db.scalars(select(Folder).where(Folder.user_id == user_id).order_by(Folder.name)).all()
    )


def get_folder(db: Session, user_id: str, folder_id: str) -> Folder | None:
    return db.scalar(select(Folder).where(Folder.id == folder_id, Folder.user_id == user_id))


def get_folder_by_name(db: Session, user_id: str, name: str) -> Folder | None:
    return db.scalar(select(Folder).where(Folder.user_id == user_id, Folder.name == name))


def create_folder(db: Session, folder: Folder) -> Folder:
    db.add(folder)
    db.commit()
    db.refresh(folder)
    return folder


def storage_overview(db: Session, user_id: str) -> StorageOverview:
    used = db.scalar(
        select(func.coalesce(func.sum(File.size_bytes), 0)).where(
            File.user_id == user_id, File.status == FileStatus.ACTIVE.value
        )
    ) or 0
    file_count = db.scalar(
        select(func.count()).select_from(File).where(
            File.user_id == user_id, File.status == FileStatus.ACTIVE.value
        )
    ) or 0
    folder_count = db.scalar(
        select(func.count()).select_from(Folder).where(Folder.user_id == user_id)
    ) or 0
    pending = db.scalar(
        select(func.count()).select_from(File).where(
            File.user_id == user_id, File.index_status == IndexStatus.PENDING.value
        )
    ) or 0
    failed = db.scalar(
        select(func.count()).select_from(File).where(
            File.user_id == user_id, File.index_status == IndexStatus.FAILED.value
        )
    ) or 0
    return StorageOverview(
        used_bytes=int(used),
        quota_bytes=15 * 1024**3,
        file_count=file_count,
        folder_count=folder_count,
        index_pending_count=pending,
        index_failed_count=failed,
    )


def files_with_checksum(db: Session, user_id: str) -> list[File]:
    return list(
        db.scalars(
            select(File).where(
                File.user_id == user_id,
                File.status == FileStatus.ACTIVE.value,
                File.checksum.isnot(None),
            )
        ).all()
    )


def files_needing_classification(db: Session, user_id: str) -> list[File]:
    return list(
        db.scalars(
            select(File).where(
                File.user_id == user_id,
                File.status == FileStatus.ACTIVE.value,
            )
        ).all()
    )
