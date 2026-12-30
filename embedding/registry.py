"""Embedding model registry + provider factory.

Records model name / dimension / version so `embedding_model_versions` can be
populated and search results can be attributed to a model version.
"""

from __future__ import annotations

from dataclasses import dataclass

from embedding.provider import EmbeddingProvider
from embedding.sentence_transformer import SentenceTransformerEmbeddingProvider


@dataclass(frozen=True)
class EmbeddingModelInfo:
    name: str
    dimension: int
    version: str
    lang: str = "zh/en"


MODELS: dict[str, EmbeddingModelInfo] = {
    "BAAI/bge-small-zh-v1.5": EmbeddingModelInfo(
        name="BAAI/bge-small-zh-v1.5", dimension=512, version="bge-small-zh-v1.5", lang="zh/en"
    ),
    "BAAI/bge-small-en-v1.5": EmbeddingModelInfo(
        name="BAAI/bge-small-en-v1.5", dimension=384, version="bge-small-en-v1.5", lang="en"
    ),
}

DEFAULT_MODEL = "BAAI/bge-small-zh-v1.5"


def get_model_info(model_name: str) -> EmbeddingModelInfo:
    return MODELS[model_name]


def create_provider(
    model_name: str = DEFAULT_MODEL,
    device: str = "cpu",
    batch_size: int = 32,
) -> EmbeddingProvider:
    info = get_model_info(model_name)
    return SentenceTransformerEmbeddingProvider(
        model_name=info.name,
        dimension=info.dimension,
        version=info.version,
        device=device,
        batch_size=batch_size,
    )
