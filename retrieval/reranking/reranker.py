"""Reranker contract + real cross-encoder implementation with graceful fallback.

`CrossEncoderReranker` re-scores candidates with a true cross-encoder model
(sentence-transformers). If the model is unavailable, loading fails, or a call
exceeds the timeout, it degrades to a no-op (returns the original order) and
marks the result — it never invents scores.
"""

from __future__ import annotations

import concurrent.futures
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Candidate:
    doc_id: str
    score: float
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class RerankResult:
    candidates: list[Candidate]
    model: str | None = None
    degraded: bool = False
    note: str | None = None


class Reranker(ABC):
    @abstractmethod
    def rerank(self, query: str, candidates: list[Candidate], top_k: int) -> RerankResult: ...


class NoopReranker(Reranker):
    """Honest fallback: returns candidates in their original order."""

    def rerank(self, query: str, candidates: list[Candidate], top_k: int) -> RerankResult:
        kept = candidates[:top_k]
        return RerankResult(candidates=kept, degraded=True, note="reranker unavailable — original order")


class CrossEncoderReranker(Reranker):
    def __init__(
        self,
        model_name: str = "BAAI/bge-reranker-base",
        device: str = "cpu",
        timeout_seconds: float = 10.0,
    ):
        self.model_name = model_name
        self.device = device
        self.timeout_seconds = timeout_seconds
        self._model = None
        self._lock = threading.Lock()

    def _load(self):
        from sentence_transformers import CrossEncoder

        self._model = CrossEncoder(self.model_name, device=self.device)

    def rerank(self, query: str, candidates: list[Candidate], top_k: int) -> RerankResult:
        if not candidates:
            return RerankResult(candidates=[])

        if self._model is None:
            try:
                with self._lock:
                    if self._model is None:
                        self._load()
            except Exception as exc:  # noqa: BLE001 — honest degradation
                kept = candidates[:top_k]
                return RerankResult(
                    candidates=kept,
                    degraded=True,
                    note=f"reranker failed to load: {exc}",
                )

        pairs = [(query, c.text) for c in candidates]
        try:
            scores = self._predict_with_timeout(pairs)
            for idx, c in enumerate(candidates):
                c.metadata["rank_before"] = idx + 1
                c.metadata["rerank_score"] = float(scores[idx])
            reranked = sorted(candidates, key=lambda c: c.metadata.get("rerank_score", 0.0), reverse=True)
            for i, c in enumerate(reranked):
                c.metadata["rank_after"] = i + 1
            kept = reranked[:top_k]
            return RerankResult(candidates=kept, model=self.model_name)
        except concurrent.futures.TimeoutError:
            kept = candidates[:top_k]
            return RerankResult(
                candidates=kept, degraded=True, note="reranker timed out — original order"
            )
        except Exception as exc:  # noqa: BLE001
            kept = candidates[:top_k]
            return RerankResult(
                candidates=kept, degraded=True, note=f"reranker error: {exc}"
            )

    def _predict_with_timeout(self, pairs: list[tuple[str, str]]) -> list[float]:
        assert self._model is not None
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
            future = ex.submit(self._model.predict, pairs)
            return [float(s) for s in future.result(timeout=self.timeout_seconds)]
