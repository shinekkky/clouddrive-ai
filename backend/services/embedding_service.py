"""Embedding provider lifecycle (lazy singleton + honest failure handling).

The BGE model is loaded on first use; if loading/inference fails (e.g. the model
cache is missing and the network is unavailable), the service remembers the
failure and reports `None` instead of retrying on every upload — callers then
mark files `parsed` (not `indexed`) and vector search degrades honestly.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.core.ids import new_id
from backend.models.file import EmbeddingModelVersion

_provider = None
_unavailable = False


def _create_provider():
    from embedding.registry import create_provider, get_model_info

    info = get_model_info(settings.embedding_model)
    return create_provider(settings.embedding_model, device=settings.embedding_device)


def get_provider():
    global _provider, _unavailable
    if _provider is not None:
        return _provider
    if _unavailable:
        return None
    try:
        _provider = _create_provider()
        return _provider
    except Exception:  # noqa: BLE001
        _unavailable = True
        return None


def embed_batch(texts: list[str]) -> list[list[float]] | None:
    global _unavailable
    provider = get_provider()
    if provider is None:
        return None
    try:
        return provider.embed(texts)
    except Exception:  # noqa: BLE001 — remember failure, don't retry
        _unavailable = True
        _provider = None
        return None


def provider_info() -> dict | None:
    provider = get_provider()
    if provider is None:
        return None
    return {"name": provider.name, "dimension": provider.dimension, "version": provider.version}


def ensure_model_version(db: Session) -> str | None:
    """Register the active embedding model; return its id (or None if unavailable)."""
    info = provider_info()
    if info is None:
        return None
    existing = db.scalar(
        select(EmbeddingModelVersion).where(EmbeddingModelVersion.model_name == info["name"])
    )
    if existing is not None:
        return existing.id
    row = EmbeddingModelVersion(
        id=new_id("emv_"),
        model_name=info["name"],
        provider="sentence-transformers",
        dimension=info["dimension"],
        version=info["version"],
        is_active=True,
    )
    db.add(row)
    db.commit()
    return row.id
