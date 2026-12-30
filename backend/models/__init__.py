"""SQLAlchemy ORM models — the single source of truth for the database schema.

Importing this package registers every model on `Base.metadata` so
`Base.metadata.create_all` produces the full schema (see core/database.py).
"""

from backend.core.database import Base
from backend.models.assistant import AssistantConversation, AssistantMessage
from backend.models.assistant_extra import AssistantCitation, FileSummary
from backend.models.evaluation import EvaluationRun
from backend.models.audit import AuditLog
from backend.models.event import UserEvent
from backend.models.experiment import Experiment, ExperimentEvent
from backend.models.feedback import UserFeedback
from backend.models.file import (
    EmbeddingModelVersion,
    File,
    FileChunk,
    FileVersion,
    Folder,
    ParseTask,
)
from backend.models.organization import (
    ClassificationResult,
    FileRelation,
    OrganizationOperation,
    OrganizationSuggestion,
    SimilarityGroup,
)
from backend.models.recommendation import Recommendation
from backend.models.search import SearchLog, SearchResult
from backend.models.tag import FileTag, Tag
from backend.models.user import User

__all__ = [
    "Base",
    "User",
    "Folder",
    "File",
    "FileVersion",
    "FileChunk",
    "EmbeddingModelVersion",
    "ParseTask",
    "Tag",
    "FileTag",
    "SearchLog",
    "SearchResult",
    "UserEvent",
    "Recommendation",
    "Experiment",
    "ExperimentEvent",
    "ClassificationResult",
    "OrganizationOperation",
    "OrganizationSuggestion",
    "SimilarityGroup",
    "FileRelation",
    "AssistantConversation",
    "AssistantMessage",
    "AssistantCitation",
    "FileSummary",
    "UserFeedback",
    "AuditLog",
    "EvaluationRun",
]
