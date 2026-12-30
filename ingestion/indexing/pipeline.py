"""Indexing pipeline: bytes → parse → chunk → (optional) embed.

Pure orchestration; the backend persists the returned `IndexedDocument` into
`file_chunks` and updates `files.index_status`. Embeddings are produced only when
a real `EmbeddingProvider` is supplied.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from embedding.provider import EmbeddingProvider
from ingestion.chunking.chunker import Chunk, ChunkConfig, chunk_sections
from ingestion.parsers.base import ParsedDocument
from ingestion.parsers.registry import get_parser


@dataclass
class IndexedDocument:
    chunks: list[Chunk] = field(default_factory=list)
    embeddings: list[list[float]] | None = None
    parser_name: str | None = None
    parser_version: str | None = None
    title: str | None = None
    metadata: dict = field(default_factory=dict)
    status: str = "skipped"  # indexed | parsed | skipped | failed
    error: str | None = None


def index_file(
    data: bytes,
    filename: str,
    mime_type: str,
    embed: EmbeddingProvider | None = None,
    chunk_config: ChunkConfig | None = None,
) -> IndexedDocument:
    parser = get_parser(mime_type, filename)
    if parser is None:
        return IndexedDocument(status="skipped", error=f"no parser for {mime_type} ({filename})")

    try:
        parsed: ParsedDocument = parser.parse(data, filename)
    except Exception as exc:  # noqa: BLE001 — surface parse failure to caller
        return IndexedDocument(
            status="failed",
            error=f"{type(exc).__name__}: {exc}",
            parser_name=parser.name,
            parser_version=f"{parser.name}:{parser.version}",
        )

    chunks = chunk_sections(parsed.sections, chunk_config or ChunkConfig())
    if not chunks:
        return IndexedDocument(
            status="skipped",
            error="empty text after parsing",
            parser_name=parser.name,
            parser_version=f"{parser.name}:{parser.version}",
            title=parsed.title,
            metadata=parsed.metadata,
        )

    embeddings: list[list[float]] | None = None
    if embed is not None:
        try:
            vectors = embed.embed([c.text for c in chunks])
        except Exception:  # noqa: BLE001 — embedding failure is non-fatal (status parsed)
            vectors = None
        if vectors and len(vectors) == len(chunks):
            embeddings = vectors

    return IndexedDocument(
        chunks=chunks,
        embeddings=embeddings,
        parser_name=parser.name,
        parser_version=f"{parser.name}:{parser.version}",
        title=parsed.title,
        metadata=parsed.metadata,
        status="indexed" if embeddings is not None else "parsed",
    )
