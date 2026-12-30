"""Evaluation orchestration + run history."""

from __future__ import annotations

from time import perf_counter

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.ids import new_id
from backend.models.evaluation import EvaluationRun


def run_assistant_eval(db: Session, user_id: str) -> dict:
    from evaluation.assistant import run as assistant_run

    t0 = perf_counter()
    report = assistant_run.run(db, user_id, judge=True)
    duration = int((perf_counter() - t0) * 1000)
    metrics = report["metrics"]
    db.add(
        EvaluationRun(
            id=new_id("er_"), user_id=user_id, run_type="assistant",
            dataset_version=report["dataset_version"], model=report["model"],
            metrics=metrics,
            summary=f"Recall@5={metrics.get('retrieval_recall@5')} Refusal={metrics.get('correct_refusal_rate')} Acc={metrics.get('answer_accuracy')}",
            duration_ms=duration,
        )
    )
    db.commit()
    report["duration_ms"] = duration
    report["run_id"] = _last_id(db, user_id, "assistant")
    return report


def run_classification_eval(db: Session, user_id: str) -> dict:
    from evaluation.classification import run as classification_run

    t0 = perf_counter()
    report = classification_run.run(db, user_id)
    duration = int((perf_counter() - t0) * 1000)
    rule_m = report["rule"]
    llm_m = report.get("llm") or {}
    metrics = {"rule_accuracy": rule_m["accuracy"], "rule_macro_f1": rule_m["macro_f1"], "llm_accuracy": llm_m.get("accuracy"), "llm_macro_f1": llm_m.get("macro_f1")}
    db.add(
        EvaluationRun(
            id=new_id("er_"), user_id=user_id, run_type="classification",
            dataset_version=report["dataset_version"], model=report["model"],
            metrics=metrics,
            summary=f"rule acc={rule_m['accuracy']} f1={rule_m['macro_f1']} / llm acc={llm_m.get('accuracy')} f1={llm_m.get('macro_f1')}",
            duration_ms=duration,
        )
    )
    db.commit()
    report["duration_ms"] = duration
    report["run_id"] = _last_id(db, user_id, "classification")
    return report


def list_runs(db: Session, user_id: str, run_type: str | None = None) -> list[EvaluationRun]:
    stmt = select(EvaluationRun).where(EvaluationRun.user_id == user_id).order_by(EvaluationRun.executed_at.desc())
    if run_type:
        stmt = stmt.where(EvaluationRun.run_type == run_type)
    return list(db.scalars(stmt.limit(50)).all())


def _last_id(db: Session, user_id: str, run_type: str) -> str | None:
    runs = list_runs(db, user_id, run_type)
    return runs[0].id if runs else None
