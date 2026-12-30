"""Benchmark metrics with graded relevance (0–3)."""

from __future__ import annotations

import math
from statistics import quantiles


def _binary(relevant: dict[str, int]) -> set[str]:
    return {fid for fid, grade in relevant.items() if grade >= 1}


def recall_at_k(ranked: list[str], relevant: dict[str, int], k: int) -> float:
    rel = _binary(relevant)
    if not rel:
        return 0.0
    return len(set(ranked[:k]) & rel) / len(rel)


def precision_at_k(ranked: list[str], relevant: dict[str, int], k: int) -> float:
    rel = _binary(relevant)
    if k == 0:
        return 0.0
    return len(set(ranked[:k]) & rel) / k


def mrr(ranked: list[str], relevant: dict[str, int]) -> float:
    rel = _binary(relevant)
    for i, doc in enumerate(ranked, start=1):
        if doc in rel:
            return 1.0 / i
    return 0.0


def _dcg(gains: list[int]) -> float:
    return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gains))


def ndcg_at_k(ranked: list[str], relevant: dict[str, int], k: int) -> float:
    gains = [relevant.get(d, 0) for d in ranked[:k]]
    dcg = _dcg(gains)
    ideal = sorted(relevant.values(), reverse=True)[:k]
    idcg = _dcg(ideal)
    return dcg / idcg if idcg else 0.0


def zero_result_rate(zero_count: int, total: int) -> float:
    return zero_count / total if total else 0.0


def p95(values: list[float]) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    n = min(20, len(values))
    return float(quantiles(values, n=n)[-1])


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0
