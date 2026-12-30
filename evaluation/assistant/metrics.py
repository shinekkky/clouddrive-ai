"""Assistant evaluation metrics.

Distinguishes auto-computable metrics (retrieval/refusal/citation) from
LLM-judged metrics (answer accuracy / evidence support), which require a judge
LLM and can be flagged for human review.
"""

from __future__ import annotations


def retrieval_recall_at_k(ranked_files: list[str], relevant: list[str], k: int = 5) -> float:
    if not relevant:
        return 0.0
    return len(set(ranked_files[:k]) & set(relevant)) / len(relevant)


def citation_precision(cited_files: list[str], expected_files: list[str]) -> float:
    if not cited_files:
        return 0.0
    expected = set(expected_files)
    return len([f for f in cited_files if f in expected]) / len(cited_files)


def citation_coverage(cited_files: list[str], expected_files: list[str]) -> float:
    if not expected_files:
        return 0.0
    cited = set(cited_files)
    return len([f for f in expected_files if f in cited]) / len(expected_files)


def refusal_rates(should_refuse: list[bool], did_refuse: list[bool]) -> dict:
    """Return correct_refusal_rate and false_refusal_rate."""
    true_refuse = sum(1 for s, d in zip(should_refuse, did_refuse) if s and d)
    total_refuse = sum(1 for s in should_refuse if s)
    correct = true_refuse / total_refuse if total_refuse else None

    false_refuse = sum(1 for s, d in zip(should_refuse, did_refuse) if not s and d)
    total_answerable = sum(1 for s in should_refuse if not s)
    false = false_refuse / total_answerable if total_answerable else None

    return {"correct_refusal_rate": correct, "false_refusal_rate": false, "refusal_total": total_refuse, "answerable_total": total_answerable}
