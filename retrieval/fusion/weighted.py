"""Normalized weighted-score fusion.

An alternative to RRF: min-max normalize each source's scores into [0,1], then
combine with a weighted sum. Real arithmetic, no random tie-breaking.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ScoredItem:
    id: str
    score: float


def _normalize(items: list[ScoredItem]) -> dict[str, float]:
    if not items:
        return {}
    mn = min(i.score for i in items)
    mx = max(i.score for i in items)
    if mx == mn:
        return {i.id: 1.0 for i in items}
    return {i.id: (i.score - mn) / (mx - mn) for i in items}


def weighted_fusion(
    lists: list[list[ScoredItem]],
    weights: list[float] | None = None,
) -> list[tuple[str, float]]:
    weights = weights or [1.0] * len(lists)
    combined: dict[str, float] = {}
    for lst, w in zip(lists, weights):
        for item_id, norm_score in _normalize(lst).items():
            combined[item_id] = combined.get(item_id, 0.0) + w * norm_score
    return sorted(combined.items(), key=lambda kv: kv[1], reverse=True)
