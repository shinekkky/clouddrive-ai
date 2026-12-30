"""Classification evaluation runner — rule vs LLM against hand-annotated truth."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.file import File, FileChunk
from backend.services import classification_service, llm_service
from evaluation.classification.dataset import DATASET_VERSION, iter_ground_truth
from evaluation.classification.metrics import (
    accuracy,
    confusion_matrix,
    macro_f1,
    per_class_stats,
)


def _content(db: Session, file_id: str) -> str:
    chunks = list(db.scalars(select(FileChunk).where(FileChunk.file_id == file_id).order_by(FileChunk.chunk_index).limit(8)).all())
    return "\n".join(c.text for c in chunks)[:1500]


def run(db: Session, user_id: str) -> dict:
    files = {f.name: f for f in db.scalars(select(File).where(File.user_id == user_id)).all()}
    truth = iter_ground_truth()
    llm = llm_service.get_llm()

    rule_pred: dict[str, str] = {}
    ai_pred: dict[str, str] = {}
    rows = []

    for name, (truth_cat, truth_sub) in truth.items():
        f = files.get(name)
        if f is None:
            continue
        text = _content(db, f.id)

        rule = classification_service.rule_classify(f.name, f.file_type, text)
        rule_pred[name] = rule["category"]

        ai = None
        if llm is not None:
            ai = classification_service.ai_classify(f.name, f.file_type, text)
        ai_pred[name] = ai["category"] if ai and "error" not in ai else rule["category"]

        rows.append({
            "filename": name,
            "truth": f"{truth_cat}/{truth_sub or ''}",
            "rule": rule["category"],
            "ai": ai["category"] if ai and "error" not in ai else None,
        })

    truth_top = {k: v[0] for k, v in truth.items()}
    rule_top = {k: v for k, v in rule_pred.items() if k in truth_top}
    ai_top = {k: v for k, v in ai_pred.items() if k in truth_top}

    def stats(pred: dict[str, str]) -> dict:
        st = per_class_stats(pred, {k: truth_top[k] for k in pred})
        return {
            "accuracy": round(accuracy(pred, {k: truth_top[k] for k in pred}), 4),
            "macro_f1": round(macro_f1(st), 4),
            "per_class": st,
            "confusion_matrix": confusion_matrix(pred, {k: truth_top[k] for k in pred}),
        }

    return {
        "dataset_version": DATASET_VERSION,
        "model": llm.model if llm else None,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "total_files": len(rows),
        "rule": stats(rule_top),
        "llm": stats(ai_top) if llm else None,
        "rows": rows,
    }
