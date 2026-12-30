"""Builds a prompt context from retrieved chunks (pure, implemented)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RetrievedChunk:
    file_name: str
    chunk_index: int
    text: str
    score: float | None = None


def build_context(chunks: list[RetrievedChunk], max_tokens: int = 6000) -> str:
    """Render retrieved chunks as a citation-labelled context block.

    Each chunk is labelled `[source: <file_name>#<chunk_index>]` so the generator
    can reference it and the validator can trace it back to source.
    """
    parts: list[str] = []
    used = 0
    for c in chunks:
        header = f"[source: {c.file_name}#{c.chunk_index}]"
        body = f"{header}\n{c.text.strip()}"
        # Rough token cap (CJK char ≈ 1 token, latin ≈ 4 chars/token).
        approx = len(body) // 3
        if used + approx > max_tokens and parts:
            break
        parts.append(body)
        used += approx
    return "\n\n".join(parts)
