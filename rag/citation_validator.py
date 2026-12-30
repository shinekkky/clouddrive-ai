"""Citation validation (pure, implemented).

Ensures an assistant answer only cites evidence that actually exists in the
retrieved context — the backbone of the "refuse when no evidence" guarantee.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Citation:
    file_name: str
    chunk_index: int
    snippet: str


def validate_citations(citations: list[Citation], sources: dict[tuple[str, int], str]) -> list[Citation]:
    """Return only citations whose (file_name, chunk_index) exists and whose
    snippet appears (fuzzy) in that source text."""
    valid: list[Citation] = []
    for c in citations:
        src = sources.get((c.file_name, c.chunk_index))
        if src is None:
            continue
        if c.snippet and c.snippet.strip() not in src:
            continue
        valid.append(c)
    return valid


def has_evidence(citations: list[Citation]) -> bool:
    return len(citations) > 0
