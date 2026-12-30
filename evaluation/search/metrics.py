"""Offline search-ranking metrics (implemented, standard formulas).

Inputs are per-query ranked lists of doc ids plus a set of relevant ids.
"""

from __future__ import annotations

import math


def reciprocal_rank(ranked: list[str], relevant: set[str]) -> float:
    for i, doc in enumerate(ranked, start=1):
        if doc in relevant:
            return 1.0 / i
    return 0.0


def mrr(ranked_lists: list[list[str]], relevant_sets: list[set[str]]) -> float:
    if not ranked_lists:
        return 0.0
    return sum(reciprocal_rank(r, q) for r, q in zip(ranked_lists, relevant_sets)) / len(ranked_lists)


def dcg_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    gain = 0.0
    for i, doc in enumerate(ranked[:k], start=1):
        if doc in relevant:
            gain += 1.0 / math.log2(i + 1)
    return gain


def ndcg_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    ideal = min(len(relevant), k)
    idcg = sum(1.0 / math.log2(i + 1) for i in range(1, ideal + 1))
    if idcg == 0.0:
        return 0.0
    return dcg_at_k(ranked, relevant, k) / idcg


def recall_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    return len(set(ranked[:k]) & relevant) / len(relevant)


def precision_at_k(ranked: list[str], relevant: set[str], k: int) -> float:
    if k == 0:
        return 0.0
    return len(set(ranked[:k]) & relevant) / k
