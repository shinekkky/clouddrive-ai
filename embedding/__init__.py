"""Embedding provider layer.

A real, pluggable embedding provider with batch generation, normalization and
retry. The default implementation uses sentence-transformers with a cached
BGE model; `embedding/registry.py` maps model names to their dimension.
"""

from embedding.provider import EmbeddingProvider
from embedding.registry import (
    DEFAULT_MODEL,
    MODELS,
    EmbeddingModelInfo,
    create_provider,
    get_model_info,
)
from embedding.sentence_transformer import SentenceTransformerEmbeddingProvider

__all__ = [
    "EmbeddingProvider",
    "EmbeddingModelInfo",
    "MODELS",
    "DEFAULT_MODEL",
    "create_provider",
    "get_model_info",
    "SentenceTransformerEmbeddingProvider",
]
