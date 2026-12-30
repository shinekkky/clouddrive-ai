"""Reciprocal Rank Fusion (RRF).

Deterministically fuses multiple ranked lists. Implemented for real because it is
pure arithmetic and powers the hybrid-search pipeline once vector retrieval is
available. Formula: score(d) = sum over lists of 1 / (k + rank(d)).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RankedItem:
    id: str
    rank: int  # 1-based


def reciprocal_rank_fusion(
    lists: list[list[RankedItem]], k: int = 60
) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranked in lists:
        for item in ranked:
            scores[item.id] = scores.get(item.id, 0.0) + 1.0 / (k + item.rank)
    return sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
