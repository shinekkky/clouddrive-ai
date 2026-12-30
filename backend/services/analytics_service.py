"""Analytics aggregation over `user_events`, `search_logs`, and `recommendations`.

All figures are computed from stored data with SQL — real numbers, no mock
dashboards. Metric definitions are documented in docs/analytics/metric_system.md.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.event import UserEvent
from backend.models.file import File
from backend.models.search import SearchLog
from backend.schemas.analytics import (
    FeedbackAnalysisResponse,
    FileTypePerformanceResponse,
    FunnelStage,
    OverviewResponse,
    QueryTypeResponse,
    RecommendationFunnelResponse,
    SearchFunnelResponse,
    SearchTermsResponse,
    StrategyComparisonResponse,
    ZeroResultResponse,
)
from analytics.metrics import build_funnel, ctr, zero_result_rate


def overview(db: Session, user_id: str, period: str = "7d") -> OverviewResponse:
    counts = _event_counts(db, user_id)
    total_searches = counts.get("search_performed", 0)
    total_events = _count_events(db, user_id)

    total_files = db.scalar(
        select(func.count()).select_from(File).where(File.user_id == user_id)
    ) or 0

    zero_total = db.scalar(
        select(func.count())
        .select_from(SearchLog)
        .where(SearchLog.user_id == user_id, SearchLog.zero_result.is_(True))
    ) or 0
    all_searches = db.scalar(
        select(func.count()).select_from(SearchLog).where(SearchLog.user_id == user_id)
    ) or 0

    rec_ctr = ctr(counts.get("recommendation_clicked", 0), counts.get("recommendation_shown", 0))

    zrr = zero_result_rate(zero_total, all_searches)
    success_rate = None if zrr is None else 1.0 - zrr

    ai_usage = {
        "assistant_query": counts.get("assistant_query", 0),
        "org_suggestion_shown": counts.get("org_suggestion_shown", 0),
        "org_suggestion_accepted": counts.get("org_suggestion_accepted", 0),
    }

    return OverviewResponse(
        period=period,
        active_users=1,
        total_files=total_files,
        total_searches=total_searches,
        total_events=total_events,
        search_success_rate=success_rate,
        zero_result_rate=zrr,
        recommendation_ctr=rec_ctr,
        ai_feature_usage=ai_usage,
    )


def search_funnel(db: Session, user_id: str) -> SearchFunnelResponse:
    counts = _event_counts(db, user_id)
    with_results = db.scalar(
        select(func.count())
        .select_from(SearchLog)
        .where(SearchLog.user_id == user_id, SearchLog.zero_result.is_(False))
    ) or 0
    stages = build_funnel(
        [
            ("搜索发起", counts.get("search_performed", 0)),
            ("有结果", with_results),
            ("点击结果", counts.get("search_result_clicked", 0)),
            ("提交反馈", counts.get("search_feedback", 0)),
        ]
    )
    return SearchFunnelResponse(period="7d", stages=[FunnelStage(**s) for s in stages])


def recommendation_funnel(db: Session, user_id: str) -> RecommendationFunnelResponse:
    counts = _event_counts(db, user_id)
    stages = build_funnel(
        [
            ("推荐展示", counts.get("recommendation_shown", 0)),
            ("推荐点击", counts.get("recommendation_clicked", 0)),
            ("隐藏推荐", counts.get("recommendation_hidden", 0)),
        ]
    )
    return RecommendationFunnelResponse(period="7d", stages=[FunnelStage(**s) for s in stages])


def search_terms(db: Session, user_id: str, limit: int = 20) -> SearchTermsResponse:
    from backend import repositories

    return SearchTermsResponse(
        items=[{"query": q, "count": c} for q, c in repositories.search.top_queries(db, user_id, limit)]
    )


def zero_result(db: Session, user_id: str, limit: int = 20) -> ZeroResultResponse:
    from backend import repositories

    return ZeroResultResponse(
        items=[{"query": q, "count": c} for q, c in repositories.search.zero_result_queries(db, user_id, limit)]
    )


def strategy_comparison(db: Session, user_id: str) -> StrategyComparisonResponse:
    from statistics import quantiles

    from backend.models.search import SearchLog

    rows = db.execute(
        select(SearchLog.strategy, SearchLog.zero_result, SearchLog.latency_ms)
        .where(SearchLog.user_id == user_id)
    ).all()

    by_strategy: dict[str, dict] = {}
    for s, zero, latency in rows:
        bucket = by_strategy.setdefault(s, {"total": 0, "zero_result": 0, "latencies": []})
        bucket["total"] += 1
        if zero:
            bucket["zero_result"] += 1
        bucket["latencies"].append(latency)

    items = []
    for s, b in by_strategy.items():
        lat = b["latencies"]
        p95 = float(quantiles(lat, n=min(20, len(lat)))[-1]) if len(lat) >= 2 else (lat[0] if lat else 0.0)
        items.append(
            {
                "strategy": s,
                "total": b["total"],
                "zero_result": b["zero_result"],
                "zero_result_rate": zero_result_rate(b["zero_result"], b["total"]),
                "success_rate": 1.0 - (zero_result_rate(b["zero_result"], b["total"]) or 0.0),
                "avg_latency_ms": round(sum(lat) / len(lat), 1) if lat else None,
                "p95_latency_ms": round(p95, 1),
            }
        )
    items.sort(key=lambda x: x["strategy"])
    return StrategyComparisonResponse(items=items)


def file_type_performance(db: Session, user_id: str) -> FileTypePerformanceResponse:
    from backend.models.file import File
    from backend.models.search import SearchResult

    rows = db.execute(
        select(File.file_type, func.count())
        .join(SearchResult, SearchResult.file_id == File.id)
        .where(File.user_id == user_id)
        .group_by(File.file_type)
    ).all()
    return FileTypePerformanceResponse(
        items=[{"file_type": ft, "hits": n} for ft, n in rows]
    )


def query_type_analysis(db: Session, user_id: str) -> QueryTypeResponse:
    from backend.models.search import SearchLog

    rows = db.execute(
        select(SearchLog.query_type, func.count())
        .where(SearchLog.user_id == user_id)
        .group_by(SearchLog.query_type)
    ).all()
    return QueryTypeResponse(items=[{"query_type": qt, "count": n} for qt, n in rows])


def feedback_analysis(db: Session, user_id: str) -> FeedbackAnalysisResponse:
    from backend.models.feedback import UserFeedback

    rows = db.execute(
        select(UserFeedback.rating, func.count())
        .where(UserFeedback.user_id == user_id, UserFeedback.feedback_type == "search")
        .group_by(UserFeedback.rating)
    ).all()
    return FeedbackAnalysisResponse(items=[{"rating": r, "count": n} for r, n in rows])


def product_metrics(db: Session, user_id: str) -> dict:
    """Core product metrics with explicit calculation formulas.

    All rates return None when the denominator has no samples (no fake 0%/100%).
    - 搜索后文件打开率 = file_opened 次数 / search_performed 次数
    - 搜索结果点击率 = search_result_clicked 次数 / search_performed 次数
    - 搜索零结果率 = 零结果搜索 / 总搜索（search_logs）
    - 平均搜索响应时间 = mean(search_logs.latency_ms)
    - 分类建议采纳率 = file.classification.accepted / generated
    - 整理建议采纳率 = organization.action.executed / (executed + rejected)
    - 整理撤销率 = organization.action.undone / executed
    - 有效回答率 = assistant.answer.generated / question.submitted
    - 拒答率 = assistant.answer.refused / question.submitted
    - 引用点击率 = assistant.citation.clicked / answer.generated（有引用的回答）
    """
    counts = _event_counts(db, user_id)

    def rate(n: int, d: int) -> float | None:
        return (n / d) if d else None

    searches = counts.get("search_performed", 0)
    opened = counts.get("file_opened", 0)
    clicked = counts.get("search_result_clicked", 0)

    zero_total = db.scalar(select(func.count()).select_from(SearchLog).where(SearchLog.user_id == user_id, SearchLog.zero_result.is_(True))) or 0
    all_searches = db.scalar(select(func.count()).select_from(SearchLog).where(SearchLog.user_id == user_id)) or 0
    avg_latency = db.scalar(select(func.avg(SearchLog.latency_ms)).where(SearchLog.user_id == user_id))

    cls_gen = counts.get("file.classification.generated", 0)
    cls_acc = counts.get("file.classification.accepted", 0)
    org_exec = counts.get("organization.action.executed", 0)
    org_rej = counts.get("organization.suggestion.rejected", 0)
    org_undo = counts.get("organization.action.undone", 0)
    q_sub = counts.get("assistant.question.submitted", 0)
    a_gen = counts.get("assistant.answer.generated", 0)
    a_ref = counts.get("assistant.answer.refused", 0)
    c_click = counts.get("assistant.citation.clicked", 0)

    return {
        "search_open_rate": rate(opened, searches),
        "search_ctr": rate(clicked, searches),
        "search_zero_result_rate": rate(zero_total, all_searches),
        "search_avg_latency_ms": round(float(avg_latency), 1) if avg_latency else None,
        "classification_acceptance_rate": rate(cls_acc, cls_gen),
        "organization_suggestion_acceptance_rate": rate(org_exec, org_exec + org_rej),
        "organization_undo_rate": rate(org_undo, org_exec),
        "assistant_answer_rate": rate(a_gen, q_sub),
        "assistant_refusal_rate": rate(a_ref, q_sub),
        "citation_click_rate": rate(c_click, a_gen),
    }


def ai_metrics(db: Session, user_id: str) -> dict:
    """Aggregate Round-3 organization + assistant event counts."""
    counts = _event_counts(db, user_id)
    org_keys = [
        "file.classification.generated", "file.classification.accepted",
        "file.tag.generated", "file.duplicate.detected", "file.similarity.detected",
        "organization.suggestion.rejected", "organization.action.executed", "organization.action.undone",
    ]
    assistant_keys = [
        "assistant.conversation.created", "assistant.question.submitted",
        "assistant.answer.generated", "assistant.answer.refused",
        "assistant.citation.clicked", "assistant.summary.generated", "assistant.compare.generated",
    ]
    generated = counts.get("file.classification.generated", 0)
    accepted = counts.get("file.classification.accepted", 0)
    answered = counts.get("assistant.answer.generated", 0)
    refused = counts.get("assistant.answer.refused", 0)
    questions = counts.get("assistant.question.submitted", 0)
    return {
        "organization": {k: counts.get(k, 0) for k in org_keys},
        "assistant": {k: counts.get(k, 0) for k in assistant_keys},
        "classification_acceptance_rate": (accepted / generated) if generated else None,
        "assistant_answer_rate": (answered / questions) if questions else None,
        "assistant_refusal_rate": (refused / questions) if questions else None,
    }


def _event_counts(db: Session, user_id: str) -> dict[str, int]:
    rows = db.execute(
        select(UserEvent.event_name, func.count())
        .where(UserEvent.user_id == user_id)
        .group_by(UserEvent.event_name)
    ).all()
    return {name: count for name, count in rows}


def _count_events(db: Session, user_id: str) -> int:
    return db.scalar(
        select(func.count()).select_from(UserEvent).where(UserEvent.user_id == user_id)
    ) or 0
