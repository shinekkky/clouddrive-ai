"""Embedding provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """Produces normalized embedding vectors for text."""

    name: str
    dimension: int
    version: str

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one normalized vector per input text (same order)."""
