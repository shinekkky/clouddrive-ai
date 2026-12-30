"""File summarization contract (interface-only).

Produces a short summary of a file's content. Needs an LLM; round 1 ships the
interface only — the backend surfaces "not implemented" instead of emitting
fabricated summaries.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class Summarizer(ABC):
    @abstractmethod
    def summarize(self, text: str, max_chars: int = 300) -> str:
        raise NotImplementedError("Summarization is not implemented yet.")
