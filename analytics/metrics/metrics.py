"""Pure metric calculators (implemented).

Each function is deterministic and testable; the backend AnalyticsService feeds
them rows from `user_events` / `search_logs` / `recommendations`.
"""

from __future__ import annotations

from statistics import quantiles


def rate(numerator: int | float, denominator: int | float) -> float | None:
    if denominator == 0:
        return None
    return numerator / denominator


def search_adoption_rate(users_with_search: int, active_users: int) -> float | None:
    return rate(users_with_search, active_users)


def search_success_rate(successful_searches: int, total_searches: int) -> float | None:
    """Searches with at least one result and (optionally) a click."""
    return rate(successful_searches, total_searches)


def zero_result_rate(zero_result_searches: int, total_searches: int) -> float | None:
    return rate(zero_result_searches, total_searches)


def ctr(clicks: int, impressions: int) -> float | None:
    return rate(clicks, impressions)


def abandonment_rate(abandoned: int, total: int) -> float | None:
    return rate(abandoned, total)


def p95_latency(latencies_ms: list[float]) -> float | None:
    if not latencies_ms:
        return None
    return float(quantiles(latencies_ms, n=20)[18])  # 95th percentile


def acceptance_rate(accepted: int, shown: int) -> float | None:
    return rate(accepted, shown)


def manual_correction_rate(corrected: int, applied: int) -> float | None:
    return rate(corrected, applied)


def undo_rate(undone: int, applied: int) -> float | None:
    return rate(undone, applied)


def build_funnel(stages: list[tuple[str, int]]) -> list[dict]:
    """Convert (stage, count) pairs into funnel stages with conversion rates."""
    out: list[dict] = []
    top = stages[0][1] if stages else 0
    for name, count in stages:
        out.append(
            {
                "stage": name,
                "count": count,
                "conversion_rate": rate(count, top) if top else None,
            }
        )
    return out
