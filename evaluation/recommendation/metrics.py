"""Offline recommendation metrics (implemented, standard formulas)."""

from __future__ import annotations


def recall_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    return len(set(recommended[:k]) & relevant) / len(relevant)


def coverage(recommended_ids: list[str], catalog_ids: set[str]) -> float:
    if not catalog_ids:
        return 0.0
    return len(set(recommended_ids) & catalog_ids) / len(catalog_ids)


def diversity(recommended: list[list[str]], catalog_tags: dict[str, str]) -> float:
    """Average pairwise tag dissimilarity of the recommended items (1.0 = all different)."""
    tags = [catalog_tags.get(i, "") for i in recommended]
    if len(tags) < 2:
        return 0.0
    pairs = 0
    diff = 0
    for i in range(len(tags)):
        for j in range(i + 1, len(tags)):
            pairs += 1
            if tags[i] != tags[j]:
                diff += 1
    return diff / pairs


def duplicate_exposure_rate(shown_ids: list[str], already_seen: set[str]) -> float:
    if not shown_ids:
        return 0.0
    return len([i for i in shown_ids if i in already_seen]) / len(shown_ids)
