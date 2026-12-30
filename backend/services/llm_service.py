"""LLM provider lifecycle (lazy singleton + honest availability reporting).

Resolves credentials/config from environment variables (never hardcoded):
    LLM_API_KEY   → falls back to ANTHROPIC_AUTH_TOKEN
    LLM_BASE_URL  → falls back to ANTHROPIC_BASE_URL
    LLM_MODEL     → defaults to settings.llm_model

When no API key is configured, `get_llm()` returns None and every LLM-dependent
feature reports "unavailable" instead of fabricating a model answer.
"""

from __future__ import annotations

import os

from backend.core.config import settings
from llm.anthropic_provider import AnthropicProvider
from llm.provider import LLMProvider

_llm: LLMProvider | None = None
_resolved = False


def _resolve() -> LLMProvider | None:
    api_key = settings.llm_api_key or os.environ.get("ANTHROPIC_AUTH_TOKEN", "")
    base_url = settings.llm_base_url or os.environ.get("ANTHROPIC_BASE_URL", "")
    if not api_key:
        return None
    return AnthropicProvider(
        api_key=api_key,
        base_url=base_url,
        model=settings.llm_model,
        timeout=settings.llm_timeout,
    )


def get_llm() -> LLMProvider | None:
    global _llm, _resolved
    if not _resolved:
        _llm = _resolve()
        _resolved = True
    return _llm


def status() -> dict:
    llm = get_llm()
    return {
        "available": llm is not None,
        "provider": llm.name if llm else None,
        "model": llm.model if llm else settings.llm_model,
    }


def reset() -> None:
    global _llm, _resolved
    _llm = None
    _resolved = False
