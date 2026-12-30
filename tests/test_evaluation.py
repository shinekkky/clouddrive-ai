"""Evaluation dataset + metric tests."""

from __future__ import annotations

from evaluation.assistant.dataset import count as assistant_count
from evaluation.assistant.dataset import iter_cases
from evaluation.assistant.metrics import (
    citation_coverage,
    citation_precision,
    refusal_rates,
    retrieval_recall_at_k,
)
from evaluation.classification.dataset import iter_ground_truth
from evaluation.classification.metrics import accuracy, macro_f1, per_class_stats


def test_assistant_dataset_size_at_least_60():
    assert assistant_count() >= 60


def test_assistant_cases_are_reviewed():
    assert all(c.reviewed for c in iter_cases())


def test_assistant_scenario_coverage():
    scenarios = {c.scenario_type for c in iter_cases()}
    assert {"single_fact", "refusal_no_file", "refusal_insufficient", "comparison", "summary"} <= scenarios


def test_classification_ground_truth_size():
    assert len(iter_ground_truth()) >= 20


def test_refusal_rates():
    r = refusal_rates([True, True, False, False], [True, False, False, True])
    assert r["correct_refusal_rate"] == 0.5
    assert r["false_refusal_rate"] == 0.5


def test_citation_metrics():
    assert citation_precision(["a", "b"], ["a"]) == 0.5
    assert citation_coverage(["a"], ["a", "b"]) == 0.5


def test_retrieval_recall():
    assert retrieval_recall_at_k(["a", "b", "c"], ["b", "z"], 5) == 0.5


def test_classification_metrics():
    pred = {"a": "x", "b": "y", "c": "x"}
    truth = {"a": "x", "b": "z", "c": "x"}
    assert accuracy(pred, truth) == 2 / 3
    st = per_class_stats(pred, truth)
    assert "x" in st and "y" in st and "z" in st
    assert 0.0 <= macro_f1(st) <= 1.0
