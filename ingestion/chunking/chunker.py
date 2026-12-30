"""Configurable text chunking.

Two strategies:
    fixed      — sliding window of `chunk_size` characters with `overlap`.
    paragraph  — splits on paragraph/blank-line boundaries, then packs
                 paragraphs into chunks up to `chunk_size` (structure-aware).

Each chunk records its strategy, size, overlap and source position so search
results can trace back to the original page/sheet/slide/paragraph.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ingestion.parsers.base import SourceSection

_PARAGRAPH_SPLIT = re.compile(r"\n\s*\n")


@dataclass
class Chunk:
    index: int
    text: str
    token_count: int
    source: str = "text"
    source_position: int = 1
    chunking_strategy: str = "paragraph"
    chunk_size: int = 500
    overlap: int = 50
    metadata: dict = field(default_factory=dict)


@dataclass
class ChunkConfig:
    strategy: str = "paragraph"  # "fixed" | "paragraph"
    chunk_size: int = 500
    overlap: int = 50


def _approx_tokens(text: str) -> int:
    cjk = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    latin = len(text) - cjk
    return cjk + latin // 4


def _fixed_chunk(text: str, size: int, overlap: int) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]
    step = max(size - overlap, 1)
    return [text[i : i + size] for i in range(0, len(text), step) if text[i : i + size].strip()]


def _paragraph_chunk(text: str, size: int, overlap: int) -> list[str]:
    text = text.strip()
    if not text:
        return []
    paragraphs = [p.strip() for p in _PARAGRAPH_SPLIT.split(text) if p.strip()]
    chunks: list[str] = []
    buf = ""
    for para in paragraphs:
        # A single oversized paragraph is hard-split.
        while len(para) > size:
            if buf:
                chunks.append(buf)
                buf = buf[-overlap:] if overlap else ""
            chunks.append(para[:size])
            para = para[size - overlap :] if overlap else para[size:]
        if buf and len(buf) + len(para) + 1 > size:
            chunks.append(buf)
            buf = buf[-overlap:] if overlap else ""
        buf = f"{buf}\n{para}" if buf else para
    if buf:
        chunks.append(buf)
    return chunks


def chunk_sections(sections: list[SourceSection], config: ChunkConfig | None = None) -> list[Chunk]:
    config = config or ChunkConfig()
    fn = _fixed_chunk if config.strategy == "fixed" else _paragraph_chunk
    chunks: list[Chunk] = []
    for section in sections:
        for piece in fn(section.text, config.chunk_size, config.overlap):
            chunks.append(
                Chunk(
                    index=len(chunks),
                    text=piece,
                    token_count=_approx_tokens(piece),
                    source=section.source,
                    source_position=section.position,
                    chunking_strategy=config.strategy,
                    chunk_size=config.chunk_size,
                    overlap=config.overlap,
                )
            )
    return chunks


def chunk_text(text: str, max_chars: int = 1500, overlap_chars: int = 150) -> list[Chunk]:
    """Convenience wrapper (paragraph strategy) kept for backward compatibility."""
    return chunk_sections(
        [SourceSection(source="text", position=1, text=text)],
        ChunkConfig(strategy="paragraph", chunk_size=max_chars, overlap=overlap_chars),
    )
