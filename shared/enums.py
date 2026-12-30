"""Domain enums shared across service packages (no backend import)."""

from __future__ import annotations

from enum import StrEnum


class FileType(StrEnum):
    DOCUMENT = "document"
    SPREADSHEET = "spreadsheet"
    PRESENTATION = "presentation"
    IMAGE = "image"
    PDF = "pdf"
    VIDEO = "video"
    AUDIO = "audio"
    ARCHIVE = "archive"
    OTHER = "other"


class QueryType(StrEnum):
    KEYWORD = "keyword"
    NATURAL_LANGUAGE = "natural_language"


class SearchStrategy(StrEnum):
    BM25 = "bm25"
    VECTOR = "vector"
    HYBRID = "hybrid"
    RRF = "rrf"
    RERANKER = "reranker"
    PERSONALIZED = "personalized"


class RecommendationType(StrEnum):
    RECENT = "recent"
    SIMILAR = "similar"
    RELATED = "related"
    BEHAVIORAL = "behavioral"
