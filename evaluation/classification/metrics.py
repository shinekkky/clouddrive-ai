"""Classification metrics: accuracy / precision / recall / macro-F1 / confusion matrix."""

from __future__ import annotations

from collections import defaultdict


def _top_only(label: tuple[str, str | None]) -> str:
    return label[0]


def accuracy(pred: dict[str, str], truth: dict[str, str]) -> float:
    if not truth:
        return 0.0
    return sum(1 for k, v in truth.items() if pred.get(k) == v) / len(truth)


def per_class_stats(pred: dict[str, str], truth: dict[str, str]) -> dict[str, dict]:
    classes = sorted(set(truth.values()) | set(pred.values()))
    tp = defaultdict(int)
    fp = defaultdict(int)
    fn = defaultdict(int)
    for k, t in truth.items():
        p = pred.get(k)
        if p == t:
            tp[t] += 1
        else:
            fn[t] += 1
            if p is not None:
                fp[p] += 1
    out = {}
    for c in classes:
        p = tp[c] / (tp[c] + fp[c]) if (tp[c] + fp[c]) else 0.0
        r = tp[c] / (tp[c] + fn[c]) if (tp[c] + fn[c]) else 0.0
        f1 = 2 * p * r / (p + r) if (p + r) else 0.0
        out[c] = {"precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4), "support": tp[c] + fn[c]}
    return out


def macro_f1(stats: dict[str, dict]) -> float:
    vals = [s["f1"] for s in stats.values() if s["support"] > 0]
    return sum(vals) / len(vals) if vals else 0.0


def confusion_matrix(pred: dict[str, str], truth: dict[str, str]) -> dict:
    classes = sorted(set(truth.values()) | set(pred.values()))
    idx = {c: i for i, c in enumerate(classes)}
    n = len(classes)
    matrix = [[0] * n for _ in range(n)]
    for k, t in truth.items():
        p = pred.get(k)
        if p is not None:
            matrix[idx[t]][idx[p]] += 1
    return {"classes": classes, "matrix": matrix}
