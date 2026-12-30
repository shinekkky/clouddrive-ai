"""Tokenization for search.

Handles Latin word tokens and CJK text. CJK has no whitespace word boundaries,
so we emit whole runs plus character bigrams (a common, dependency-free approach
that works well enough for filenames and short documents in round 1).
"""

from __future__ import annotations

import re

_CJK = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf]+")
_LATIN = re.compile(r"[a-zA-Z0-9_]+")


def tokenize(text: str) -> list[str]:
    tokens: list[str] = []
    for m in _CJK.finditer(text):
        seg = m.group()
        tokens.append(seg)
        if len(seg) > 1:
            tokens.extend(seg[i : i + 2] for i in range(len(seg) - 1))
    for m in _LATIN.finditer(text):
        tokens.append(m.group().lower())
    return tokens
