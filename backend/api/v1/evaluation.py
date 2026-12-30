"""AI evaluation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import get_current_user_id
from backend.models.evaluation import EvaluationRun
from backend.services import evaluation_service

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.post("/assistant/run", response_model=dict)
def run_assistant_eval(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> dict:
    return evaluation_service.run_assistant_eval(db, user_id)


@router.post("/classification/run", response_model=dict)
def run_classification_eval(db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> dict:
    return evaluation_service.run_classification_eval(db, user_id)


@router.get("/runs", response_model=list[dict])
def list_runs(
    run_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> list[dict]:
    runs = evaluation_service.list_runs(db, user_id, run_type)
    return [
        {
            "id": r.id, "run_type": r.run_type, "dataset_version": r.dataset_version,
            "model": r.model, "metrics": r.metrics, "summary": r.summary,
            "duration_ms": r.duration_ms, "executed_at": r.executed_at,
        }
        for r in runs
    ]


@router.get("/runs/{run_id}", response_model=dict)
def get_run(run_id: str, db: Session = Depends(get_db), user_id: str = Depends(get_current_user_id)) -> dict:
    r = db.get(EvaluationRun, run_id)
    if r is None or r.user_id != user_id:
        return {"status": "not_found"}
    return {"id": r.id, "run_type": r.run_type, "metrics": r.metrics, "summary": r.summary, "executed_at": r.executed_at}
