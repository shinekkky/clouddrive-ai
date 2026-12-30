"""Anthropic-compatible LLM provider (Bearer `auth_token` + `base_url`).

Works against api.anthropic.com or an Anthropic-compatible gateway. Reasoning
models may return thinking blocks — only text blocks are surfaced.
"""

from __future__ import annotations

import json
import re
from typing import Any

from llm.provider import LLMProvider

_JSON_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


class AnthropicProvider(LLMProvider):
    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str = "deepreasoning-ds-v4pro",
        timeout: float = 60.0,
        max_retries: int = 2,
    ):
        from anthropic import Anthropic

        self.model = model
        self.name = "anthropic"
        self._client = Anthropic(
            auth_token=api_key,
            base_url=base_url or None,
            timeout=timeout,
            max_retries=max_retries,
        )

    def _extract(self, response) -> str:
        parts = []
        for block in response.content:
            if getattr(block, "type", "") == "text":
                parts.append(block.text)
        text = "".join(parts).strip()
        # Reasoning models may emit only thinking blocks; fall back to them so a
        # "stuck" response still yields the model's output instead of empty.
        if not text:
            thinking = [getattr(b, "thinking", "") for b in response.content if getattr(b, "type", "") == "thinking"]
            text = "".join(thinking).strip()
        return text

    def generate(
        self,
        messages: list[dict],
        system: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> str:
        kwargs: dict = dict(model=self.model, max_tokens=max_tokens, system=system, messages=messages)
        if temperature:
            kwargs["temperature"] = temperature  # gateway rejects the default 0.0
        resp = self._client.messages.create(**kwargs)
        return self._extract(resp)

    def generate_json(
        self,
        messages: list[dict],
        system: str | None = None,
        max_tokens: int = 1024,
    ) -> dict[str, Any]:
        sys = (system + "\n" if system else "") + "直接输出合法 JSON 对象，不要思考过程、解释、markdown 代码块或多余文本。"
        raw = self.generate(messages, system=sys, max_tokens=max(1500, max_tokens))
        parsed = _try_parse(raw)
        if parsed is None:
            # One retry asking the model to fix the JSON.
            fix = messages + [{"role": "assistant", "content": raw}, {"role": "user", "content": "上面不是合法 JSON，请重新只输出合法 JSON 对象。"}]
            raw2 = self.generate(fix, system=sys, max_tokens=max_tokens)
            parsed = _try_parse(raw2)
        if parsed is None:
            raise ValueError(f"LLM did not return valid JSON: {raw[:200]!r}")
        return parsed


def _try_parse(raw: str) -> dict | None:
    if not raw:
        return None
    m = _JSON_FENCE.search(raw)
    candidate = m.group(1).strip() if m else raw.strip()
    try:
        obj = json.loads(candidate)
    except json.JSONDecodeError:
        # Try to salvage a leading `{...}` substring.
        start, end = candidate.find("{"), candidate.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None
        try:
            obj = json.loads(candidate[start : end + 1])
        except json.JSONDecodeError:
            return None
    return obj if isinstance(obj, dict) else None
