"""Search log & result persistence."""

from __future__ import annotations

from sqlalchemy import Integer, func, select
from sqlalchemy.orm import Session

from backend.models.search import SearchLog, SearchResult


def create_search_log(db: Session, log: SearchLog) -> SearchLog:
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def add_search_results(db: Session, results: list[SearchResult]) -> None:
    db.add_all(results)
    db.commit()


def recent_history(db: Session, user_id: str, limit: int = 20) -> list[SearchLog]:
    return list(
        db.scalars(
            select(SearchLog)
            .where(SearchLog.user_id == user_id)
            .order_by(SearchLog.created_at.desc())
            .limit(limit)
        ).all()
    )


def top_queries(db: Session, user_id: str, limit: int = 20) -> list[tuple[str, int]]:
    rows = db.execute(
        select(SearchLog.query, func.count())
        .where(SearchLog.user_id == user_id)
        .group_by(SearchLog.query)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()
    return [(r[0], r[1]) for r in rows]


def zero_result_queries(db: Session, user_id: str, limit: int = 20) -> list[tuple[str, int]]:
    rows = db.execute(
        select(SearchLog.query, func.count())
        .where(SearchLog.user_id == user_id, SearchLog.zero_result.is_(True))
        .group_by(SearchLog.query)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()
    return [(r[0], r[1]) for r in rows]


def strategy_counts(db: Session, user_id: str) -> list[tuple[str, int, int]]:
    """Return (strategy, total, zero_result) per strategy."""
    rows = db.execute(
        select(
            SearchLog.strategy,
            func.count(),
            func.sum(func.cast(SearchLog.zero_result, Integer)),
        )
        .where(SearchLog.user_id == user_id)
        .group_by(SearchLog.strategy)
    ).all()
    return [(r[0], r[1], r[2] or 0) for r in rows]
