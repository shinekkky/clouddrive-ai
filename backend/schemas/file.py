"""File & folder API contracts."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from backend.models.enums import FileStatus, FileType, IndexStatus


class FolderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    parent_id: str | None = None
    created_at: datetime


class FileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    title: str | None = None
    mime_type: str
    file_type: FileType
    size_bytes: int
    version: int
    status: FileStatus
    index_status: IndexStatus
    is_favorite: bool
    folder_id: str | None = None
    checksum: str | None = None
    created_at: datetime
    updated_at: datetime
    last_accessed_at: datetime | None = None


class FileListResponse(BaseModel):
    items: list[FileOut]
    total: int
    page: int
    page_size: int


class FileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=512)
    folder_id: str | None = None
    is_favorite: bool | None = None
    status: FileStatus | None = None


class FileFilters(BaseModel):
    file_type: FileType | None = None
    folder_id: str | None = None
    is_favorite: bool | None = None
    query: str | None = None  # name substring filter
    status: FileStatus = FileStatus.ACTIVE


class StorageOverview(BaseModel):
    used_bytes: int
    quota_bytes: int
    file_count: int
    folder_count: int
    index_pending_count: int = 0
    index_failed_count: int = 0


class UploadResult(BaseModel):
    file: FileOut
    index_status: IndexStatus
