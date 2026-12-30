"""Sentence-transformers embedding provider (real, CPU-friendly)."""

from __future__ import annotations

from embedding.provider import EmbeddingProvider


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    def __init__(
        self,
        model_name: str = "BAAI/bge-small-zh-v1.5",
        dimension: int = 512,
        version: str = "bge-small-zh-v1.5",
        device: str = "cpu",
        batch_size: int = 32,
        normalize: bool = True,
    ):
        self.name = model_name
        self.dimension = dimension
        self.version = version
        self.device = device
        self.batch_size = batch_size
        self.normalize = normalize
        self._model = None

    def _load(self):
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(self.name, device=self.device)

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if self._model is None:
            self._load()

        last_exc: Exception | None = None
        for attempt in range(2):  # one retry
            try:
                vectors = self._model.encode(
                    list(texts),
                    normalize_embeddings=self.normalize,
                    batch_size=self.batch_size,
                    show_progress_bar=False,
                    convert_to_numpy=True,
                )
                return [v.tolist() for v in vectors]
            except Exception as exc:  # noqa: BLE001 — surface after retry
                last_exc = exc
                self._model = None
                self._load()
        raise last_exc  # type: ignore[misc]
