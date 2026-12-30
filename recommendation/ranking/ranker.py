"""Ranking with diversity control (real, MMR-style greedy).

Ranks candidates by score while penalizing over-exposure of a single category —
a simple, deterministic implementation of the product's "diversity control"
requirement.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RankItem:
    id: str
    score: float
    category: str


def rank_diverse(
    items: list[RankItem],
    limit: int = 20,
    diversity_weight: float = 0.3,
) -> list[RankItem]:
    """Greedy maximal marginal relevance over a scalar category label.

    selected_score = (1 - w) * score - w * max_similarity_to_selected
    where similarity is 1.0 when the category matches a selected item, else 0.0.
    """
    pool = list(items)
    selected: list[RankItem] = []
    for _ in range(min(limit, len(items))):
        best: RankItem | None = None
        best_value = float("-inf")
        for it in pool:
            sim = max(
                (1.0 if it.category == s.category else 0.0 for s in selected),
                default=0.0,
            )
            value = (1 - diversity_weight) * it.score - diversity_weight * sim
            if value > best_value:
                best_value = value
                best = it
        if best is None:
            break
        selected.append(best)
        pool.remove(best)
    return selected
