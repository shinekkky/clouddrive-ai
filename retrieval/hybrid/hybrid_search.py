"""Hybrid search fusion.

Fuses two independent ranked lists (keyword + vector) into one, using either
RRF (default) or normalized weighted-sum. Both are real arithmetic — no random
tie-breaking, no fabricated scores.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from retrieval.fusion.rrf import RankedItem, reciprocal_rank_fusion
from retrieval.fusion.weighted import ScoredItem, weighted_fusion


@dataclass
class HybridResult:
    doc_id: str
    score: float
    sources: list[str] = field(default_factory=list)


def fuse(
    bm25: list[ScoredItem],
    vector: list[ScoredItem],
    method: str = "rrf",
    rrf_k: int = 60,
    weights: list[float] | None = None,
) -> list[HybridResult]:
    sources: dict[str, list[str]] = {}
    for item in bm25:
        sources.setdefault(item.id, []).append("bm25")
    for item in vector:
        sources.setdefault(item.id, []).append("vector")

    if method == "weighted":
        fused = weighted_fusion([bm25, vector], weights=weights or [1.0, 1.0])
        return [HybridResult(doc_id=i, score=s, sources=sources.get(i, [])) for i, s in fused]

    # RRF (default)
    def to_ranked(items: list[ScoredItem]) -> list[RankedItem]:
        return [RankedItem(id=i.id, rank=rank) for rank, i in enumerate(items, start=1)]

    fused = reciprocal_rank_fusion([to_ranked(bm25), to_ranked(vector)], k=rrf_k)
    return [HybridResult(doc_id=i, score=s, sources=sources.get(i, [])) for i, s in fused]
