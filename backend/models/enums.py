"""Backend enums.

Domain-level enums (FileType, QueryType, SearchStrategy, RecommendationType) are
re-exported from `shared.enums` so non-backend packages can use them without
importing the backend. Storage/backend-internal enums live here.

Stored as strings in the database (portable across SQLite/PostgreSQL) and
enforced at the application/schema layer. Production may add CHECK constraints.
"""

from __future__ import annotations

from enum import StrEnum

from shared.enums import (  # re-export for convenience
    FileType,
    QueryType,
    RecommendationType,
    SearchStrategy,
)

__all__ = [
    "FileType",
    "QueryType",
    "RecommendationType",
    "SearchStrategy",
    "FileStatus",
    "IndexStatus",
    "ParseStatus",
    "FeedbackType",
    "OrgOperationType",
    "OrgOperationStatus",
]


class FileStatus(StrEnum):
    ACTIVE = "active"
    TRASHED = "trashed"
    DELETED = "deleted"


class IndexStatus(StrEnum):
    PENDING = "pending"        # queued for parsing/indexing
    PARSING = "parsing"
    PARSED = "parsed"          # text extracted + chunked, embeddings not yet applied
    INDEXED = "indexed"        # chunks + embeddings done
    FAILED = "failed"          # parse failed
    SKIPPED = "skipped"        # type not supported for content extraction


class ParseStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class FeedbackType(StrEnum):
    SEARCH = "search"
    RECOMMENDATION = "recommendation"
    ASSISTANT = "assistant"
    ORGANIZATION = "organization"


class OrgOperationType(StrEnum):
    CLASSIFY = "classify"
    TAG = "tag"
    RENAME = "rename"
    MERGE_FOLDER = "merge_folder"
    DELETE_DUPLICATE = "delete_duplicate"


class OrgOperationStatus(StrEnum):
    PENDING = "pending"
    APPLIED = "applied"
    UNDONE = "undone"
