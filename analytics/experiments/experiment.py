"""Experiment assignment (implemented: deterministic hash bucketing).

Maps a (experiment, user) pair to a variant. Deterministic so the same user
always lands in the same bucket; production can swap in a more sophisticated
assignment service without changing call sites.
"""

from __future__ import annotations

import hashlib


def assign_variant(experiment_id: str, user_id: str, variants: list[str]) -> str:
    if not variants:
        raise ValueError("variants must be non-empty")
    digest = hashlib.md5(f"{experiment_id}:{user_id}".encode("utf-8")).hexdigest()
    bucket = int(digest[:8], 16) % len(variants)
    return variants[bucket]
