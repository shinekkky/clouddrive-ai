"""File & folder business logic.

Upload flow: store bytes → parse (real parsers) → chunk (configurable strategy)
→ embed (incremental, hash-based reuse) → persist chunks + vectors. Metadata and
content stay separate; renames never re-parse; deletes cascade chunk cleanup.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException, status as http_status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from backend import repositories
from backend.core.config import settings
from backend.core.ids import new_id
from backend.models.enums import FileStatus, IndexStatus
from backend.models.file import File, FileChunk, FileVersion, Folder
from backend.models.user import User
from backend.repositories import audit as audit_repo
from backend.schemas.file import (
    FileFilters,
    FileListResponse,
    FileOut,
    FileUpdate,
    FolderOut,
    StorageOverview,
    UploadResult,
)
from backend.services import embedding_service
from ingestion.chunking.chunker import ChunkConfig
from ingestion.indexing.pipeline import index_file
from ingestion.metadata.extractor import infer_file_type


def _chunk_config() -> ChunkConfig:
    return ChunkConfig(
        strategy=settings.chunk_strategy,
        chunk_size=settings.chunk_size,
        overlap=settings.chunk_overlap,
    )


def upload_file(
    db: Session, user_id: str, filename: str, content: bytes, mime_type: str = "application/octet-stream"
) -> UploadResult:
    filename = filename or "unnamed"
    mime_type = mime_type or "application/octet-stream"

    file_id = new_id("f_")
    checksum = hashlib.sha256(content).hexdigest()
    storage_path = settings.storage_path / file_id
    storage_path.write_bytes(content)

    file_type = infer_file_type(mime_type, filename)
    file = File(
        id=file_id,
        user_id=user_id,
        name=filename,
        mime_type=mime_type,
        file_type=file_type.value,
        size_bytes=len(content),
        storage_path=str(storage_path),
        checksum=checksum,
        version=1,
        status=FileStatus.ACTIVE.value,
        index_status=IndexStatus.PENDING.value,
    )
    repositories.files.create_file(db, file)
    db.add(
        FileVersion(
            id=new_id("v_"),
            file_id=file_id,
            version=1,
            size_bytes=len(content),
            checksum=checksum,
            storage_path=str(storage_path),
        )
    )
    db.commit()

    # Parse + chunk (real parsers), then embed with incremental hash-based reuse.
    doc = index_file(content, filename, mime_type, embed=None, chunk_config=_chunk_config())
    _persist_chunks(db, user_id, file_id, doc)

    file = repositories.files.get_file(db, user_id, file_id)  # refresh
    file.title = doc.title
    file.parser = doc.parser_name
    file.parse_error = doc.error
    file.index_status = {
        "indexed": IndexStatus.INDEXED.value,
        "parsed": IndexStatus.PARSED.value,
        "skipped": IndexStatus.SKIPPED.value,
        "failed": IndexStatus.FAILED.value,
    }[doc.status]
    db.commit()

    _recompute_storage_used(db, user_id)
    audit_repo.audit(
        db, user_id, "file.upload", "file", file_id,
        after={"name": filename, "index_status": file.index_status, "parser": doc.parser_name},
    )
    return UploadResult(file=FileOut.model_validate(file), index_status=file.index_status)


def _persist_chunks(db: Session, user_id: str, file_id: str, doc) -> None:
    if not doc.chunks:
        return
    from ingestion.chunking.chunker import Chunk as _C

    chunks: list[_C] = doc.chunks

    # Incremental embedding: reuse vectors for chunk text we already embedded.
    existing_rows = db.execute(
        select(FileChunk.text_hash, FileChunk.embedding)
        .join(File, File.id == FileChunk.file_id)
        .where(File.user_id == user_id, FileChunk.embedding.isnot(None))
    ).all()
    existing_by_hash = {h: e for h, e in existing_rows if h}

    hashes = [hashlib.sha256(c.text.encode("utf-8")).hexdigest() for c in chunks]
    reused = {h: existing_by_hash[h] for h in hashes if h in existing_by_hash}
    new_indexes = [i for i, h in enumerate(hashes) if h not in reused]

    embeddings: list[list[float]] | None = None
    if new_indexes:
        embeddings = embedding_service.embed_batch([chunks[i].text for i in new_indexes])

    # Map chunk index → freshly computed embedding (only for chunks not reused).
    new_embed_map: dict[int, list[float]] = {}
    if embeddings is not None:
        new_embed_map = {idx: embeddings[pos] for pos, idx in enumerate(new_indexes)}

    model_version_id = None
    if reused or new_embed_map:
        model_version_id = embedding_service.ensure_model_version(db)

    for i, chunk in enumerate(chunks):
        h = hashes[i]
        if h in reused:
            vec = reused[h]
        elif i in new_embed_map:
            vec = new_embed_map[i]
        else:
            vec = None
        db.add(
            FileChunk(
                id=new_id("c_"),
                file_id=file_id,
                chunk_index=chunk.index,
                text=chunk.text,
                token_count=chunk.token_count,
                source=chunk.source,
                source_position=chunk.source_position,
                chunking_strategy=chunk.chunking_strategy,
                chunk_size=chunk.chunk_size,
                overlap=chunk.overlap,
                parser_version=doc.parser_version,
                text_hash=h,
                embedding_model_version_id=model_version_id,
                embedding=vec,
            )
        )
    db.commit()


def reindex_file(db: Session, user_id: str, file_id: str) -> File:
    """Re-parse + re-chunk + re-embed a single file (used after model/config changes)."""
    file = get_file(db, user_id, file_id)
    content = read_content(file)
    doc = index_file(content, file.name, file.mime_type, embed=None, chunk_config=_chunk_config())
    db.execute(delete(FileChunk).where(FileChunk.file_id == file_id))
    db.commit()
    _persist_chunks(db, user_id, file_id, doc)

    file = repositories.files.get_file(db, user_id, file_id)
    file.title = doc.title
    file.parser = doc.parser_name
    file.parse_error = doc.error
    file.index_status = {
        "indexed": IndexStatus.INDEXED.value,
        "parsed": IndexStatus.PARSED.value,
        "skipped": IndexStatus.SKIPPED.value,
        "failed": IndexStatus.FAILED.value,
    }[doc.status]
    db.commit()
    return file


def reindex_all(db: Session, user_id: str) -> int:
    files = list(
        db.scalars(select(File).where(File.user_id == user_id, File.status == FileStatus.ACTIVE.value)).all()
    )
    for f in files:
        reindex_file(db, user_id, f.id)
    return len(files)


def list_files(
    db: Session, user_id: str, filters: FileFilters, page: int, page_size: int
) -> FileListResponse:
    items, total = repositories.files.list_files(db, user_id, filters, page, page_size)
    return FileListResponse(
        items=[FileOut.model_validate(f) for f in items],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_file(db: Session, user_id: str, file_id: str) -> File:
    file = repositories.files.get_file(db, user_id, file_id)
    if file is None or file.status == FileStatus.DELETED.value:
        raise HTTPException(http_status.HTTP_404_NOT_FOUND, "File not found")
    return file


def read_content(file: File) -> bytes:
    if not file.storage_path:
        raise HTTPException(http_status.HTTP_404_NOT_FOUND, "File content unavailable")
    return Path(file.storage_path).read_bytes()


def update_file(db: Session, user_id: str, file_id: str, update: FileUpdate) -> File:
    file = get_file(db, user_id, file_id)
    values = update.model_dump(exclude_unset=True)
    # Rename must not touch index_status or chunks (no re-parse / re-embed).
    repositories.files.update_file(db, file, **values)
    audit_repo.audit(
        db, user_id, "file.update", "file", file_id,
        before={"name": file.name}, after=values,
    )
    return file


def delete_file(db: Session, user_id: str, file_id: str) -> None:
    file = get_file(db, user_id, file_id)
    # Cascade index cleanup: remove chunks + vectors synchronously.
    db.execute(delete(FileChunk).where(FileChunk.file_id == file_id))
    repositories.files.soft_delete_file(db, file)
    audit_repo.audit(db, user_id, "file.delete", "file", file_id, before={"name": file.name})
    _recompute_storage_used(db, user_id)


def storage_overview(db: Session, user_id: str) -> StorageOverview:
    return repositories.files.storage_overview(db, user_id)


def list_folders(db: Session, user_id: str) -> list[FolderOut]:
    return [FolderOut.model_validate(f) for f in repositories.files.list_folders(db, user_id)]


def create_folder(db: Session, user_id: str, name: str, parent_id: str | None = None) -> Folder:
    folder = Folder(id=new_id("d_"), user_id=user_id, parent_id=parent_id, name=name)
    return repositories.files.create_folder(db, folder)


def get_or_create_folder(db: Session, user_id: str, name: str) -> Folder:
    existing = repositories.files.get_folder_by_name(db, user_id, name)
    if existing:
        return existing
    return create_folder(db, user_id, name)


def _recompute_storage_used(db: Session, user_id: str) -> None:
    user = db.get(User, user_id)
    if user is None:
        return
    used = db.scalar(
        select(func.coalesce(func.sum(File.size_bytes), 0)).where(
            File.user_id == user_id, File.status == FileStatus.ACTIVE.value
        )
    ) or 0
    user.storage_used_bytes = int(used)
    db.commit()


def touch_accessed(db: Session, file: File) -> None:
    file.last_accessed_at = datetime.now(timezone.utc)
    db.commit()
