"""Application configuration.

Round 1 runs with zero external dependencies by default: SQLite + local disk
storage + a static dev auth token. Every value can be swapped for a production
equivalent (PostgreSQL, object storage, OAuth2) via environment variables.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Datastore ---
    database_url: str = "sqlite:///./clouddrive.db"

    # --- HTTP / security ---
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    dev_auth_token: str = "dev-token-change-me"
    dev_user_id: str = "dev-user-0001"

    # --- Storage ---
    storage_dir: str = "./data/storage"

    # --- AI capabilities ---
    embedding_provider: str = "sentence-transformers"  # sentence-transformers | none
    embedding_model: str = "BAAI/bge-small-zh-v1.5"
    embedding_device: str = "cpu"
    embedding_batch_size: int = 32
    reranker_model: str = "BAAI/bge-reranker-base"
    reranker_device: str = "cpu"
    reranker_timeout_seconds: float = 15.0
    chunk_strategy: str = "paragraph"   # paragraph | fixed
    chunk_size: int = 500
    chunk_overlap: int = 50
    llm_provider: str = "anthropic"     # anthropic | none
    llm_model: str = "deepreasoning-ds-v4pro"
    llm_api_key: str = ""               # LLM_API_KEY (falls back to ANTHROPIC_AUTH_TOKEN)
    llm_base_url: str = ""              # LLM_BASE_URL (falls back to ANTHROPIC_BASE_URL)
    llm_timeout: float = 60.0
    assistant_context_chunks: int = 12  # max chunks passed to the LLM for Q&A
    assistant_evidence_threshold: float = 0.2  # min cosine score to consider evidence
    max_upload_bytes: int = 50 * 1024 * 1024  # 50MB upload limit

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        p = Path(self.storage_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
