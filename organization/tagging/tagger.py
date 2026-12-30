"""Auto-tagging contract (interface-only).

Generates semantic tags from file name + content. Needs an LLM/classifier model;
round 1 ships the interface only — the backend surfaces "not implemented" rather
than emitting fabricated tags.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class TagSuggestion:
    name: str
    confidence: float


class Tagger(ABC):
    @abstractmethod
    def suggest(self, file_name: str, text: str | None) -> list[TagSuggestion]:
        raise NotImplementedError("Auto-tagging is not implemented yet.")
