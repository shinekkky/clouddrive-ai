"""Reranker lifecycle (lazy singleton)."""

from __future__ import annotations

from backend.core.config import settings
from retrieval.reranking.reranker import CrossEncoderReranker, Reranker

_reranker: Reranker | None = None


def get_reranker() -> Reranker:
    global _reranker
    if _reranker is None:
        _reranker = CrossEncoderReranker(
            model_name=settings.reranker_model,
            device=settings.reranker_device,
            timeout_seconds=settings.reranker_timeout_seconds,
        )
    return _reranker
