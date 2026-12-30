"""Vector store interface + an in-memory cosine implementation.

The interface is the contract; `InMemoryVectorStore` is a real, runnable cosine
store (vectors are L2-normalized by the embedding provider, so cosine ≈ dot).
Production swaps in pgvector via `PgVectorStore` (see backend/vector/pgvector.py).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class VectorHit:
    id: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class VectorItem:
    id: str
    vector: list[float]
    metadata: dict[str, Any] = field(default_factory=dict)


class VectorStore(ABC):
    @abstractmethod
    def upsert(self, item: VectorItem) -> None: ...

    @abstractmethod
    def upsert_batch(self, items: list[VectorItem]) -> None: ...

    @abstractmethod
    def search(self, query_vector: list[float], top_k: int = 20) -> list[VectorHit]: ...

    @abstractmethod
    def delete(self, id: str) -> None: ...


def _cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


class InMemoryVectorStore(VectorStore):
    """Real cosine search over in-memory vectors (round-2 default, not for prod scale)."""

    def __init__(self) -> None:
        self._vectors: dict[str, list[float]] = {}
        self._meta: dict[str, dict[str, Any]] = {}

    def upsert(self, item: VectorItem) -> None:
        self._vectors[item.id] = item.vector
        self._meta[item.id] = item.metadata

    def upsert_batch(self, items: list[VectorItem]) -> None:
        for item in items:
            self.upsert(item)

    def search(self, query_vector: list[float], top_k: int = 20) -> list[VectorHit]:
        scored = [
            VectorHit(id=i, score=_cosine(query_vector, v), metadata=dict(self._meta.get(i, {})))
            for i, v in self._vectors.items()
        ]
        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[:top_k]

    def delete(self, id: str) -> None:
        self._vectors.pop(id, None)
        self._meta.pop(id, None)
