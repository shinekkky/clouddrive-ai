"""Candidate generation.

`RecentGenerator` is real (sort by recency). Similar/related/behavioral need
embeddings or behaviour models and are interface-only — the backend surfaces
their status honestly.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from shared.enums import RecommendationType


@dataclass
class FileSignal:
    file_id: str
    last_accessed_at: datetime | None
    created_at: datetime | None


@dataclass
class CandidateItem:
    file_id: str
    score: float
    reason: str
    type: RecommendationType


class Generator(ABC):
    @abstractmethod
    def generate(self, signals: list[FileSignal], limit: int = 20) -> list[CandidateItem]:
        raise NotImplementedError


class RecentGenerator(Generator):
    def generate(self, signals: list[FileSignal], limit: int = 20) -> list[CandidateItem]:
        touched = [s for s in signals if s.last_accessed_at is not None]
        touched.sort(key=lambda s: s.last_accessed_at, reverse=True)
        out: list[CandidateItem] = []
        for i, s in enumerate(touched[:limit]):
            score = 1.0 / (i + 1)  # simple recency rank
            out.append(
                CandidateItem(
                    file_id=s.file_id,
                    score=score,
                    reason="recently used",
                    type=RecommendationType.RECENT,
                )
            )
        return out


class SimilarGenerator(Generator):
    def generate(self, signals: list[FileSignal], limit: int = 20) -> list[CandidateItem]:
        raise NotImplementedError("Similar-file recommendation needs embeddings; not implemented yet.")


class RelatedGenerator(Generator):
    def generate(self, signals: list[FileSignal], limit: int = 20) -> list[CandidateItem]:
        raise NotImplementedError("Related-file recommendation needs a co-access model; not implemented yet.")


class BehavioralGenerator(Generator):
    def generate(self, signals: list[FileSignal], limit: int = 20) -> list[CandidateItem]:
        raise NotImplementedError("Behavioral recommendation needs session history; not implemented yet.")
