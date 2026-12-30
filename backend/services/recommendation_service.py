"""Recommendation orchestration.

Recent-file recommendation is real. Similar/related/behavioral are interface-only;
the response carries an honest note about what is and isn't implemented.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import repositories
from backend.core.ids import new_id
from backend.core.status import FeatureStatus
from backend.models.enums import FileStatus, RecommendationType
from backend.models.feedback import UserFeedback
from backend.models.file import File
from backend.models.recommendation import Recommendation
from backend.schemas.file import FileOut
from backend.schemas.recommendation import (
    RecommendationFeedbackRequest,
    RecommendationItem,
    RecommendationResponse,
)
from backend.services import event_service
from recommendation.candidate_generation.generators import (
    CandidateItem,
    FileSignal,
    RecentGenerator,
)


def get_recommendations(db: Session, user_id: str, limit: int = 20) -> RecommendationResponse:
    hidden = _hidden_file_ids(db, user_id)

    files = list(
        db.scalars(
            select(File).where(File.user_id == user_id, File.status == FileStatus.ACTIVE.value)
        ).all()
    )
    signals = [
        FileSignal(file_id=f.id, last_accessed_at=f.last_accessed_at, created_at=f.created_at)
        for f in files
        if f.id not in hidden
    ]
    candidates = RecentGenerator().generate(signals, limit=limit)
    if not candidates:
        # No usage history yet — fall back to recently uploaded, labelled honestly.
        recent = sorted(signals, key=lambda s: s.created_at, reverse=True)[:limit]
        candidates = [
            CandidateItem(
                file_id=s.file_id,
                score=1.0 / (i + 1),
                reason="recently uploaded",
                type=RecommendationType.RECENT,
            )
            for i, s in enumerate(recent)
        ]

    items: list[RecommendationItem] = []
    for c in candidates:
        f = repositories.files.get_file(db, user_id, c.file_id)
        if f is None:
            continue
        rec = repositories.recommendations.create_recommendation(
            db,
            Recommendation(
                id=new_id("rec_"),
                user_id=user_id,
                file_id=c.file_id,
                recommendation_type=c.type.value,
                score=c.score,
                reason=c.reason,
            ),
        )
        items.append(
            RecommendationItem(
                id=rec.id,
                file=FileOut.model_validate(f),
                recommendation_type=c.type,
                score=c.score,
                reason=c.reason,
            )
        )

    event_service.record_event(
        db, user_id, "recommendation_shown", {"count": len(items)}, page="home"
    )
    return RecommendationResponse(
        status=FeatureStatus.IMPLEMENTED,
        items=items,
        note="相似/关联/行为推荐尚未实现，当前为「最近使用」基线推荐。",
    )


def feedback(db: Session, user_id: str, req: RecommendationFeedbackRequest) -> dict:
    rating_map = {"clicked": 1, "relevant": 1, "not_relevant": -1, "hidden": 0}
    repositories.feedback.add_feedback(
        db,
        UserFeedback(
            id=new_id("fb_"),
            user_id=user_id,
            feedback_type="recommendation",
            target_type="recommendation",
            target_id=req.recommendation_id,
            rating=rating_map.get(req.feedback, 0),
            comment=req.feedback,
        ),
    )
    if req.feedback == "clicked":
        event_service.record_event(
            db, user_id, "recommendation_clicked", {"recommendation_id": req.recommendation_id}
        )
    elif req.feedback == "hidden":
        event_service.record_event(
            db, user_id, "recommendation_hidden", {"recommendation_id": req.recommendation_id}
        )
    return {"status": "recorded"}


def _hidden_file_ids(db: Session, user_id: str) -> set[str]:
    rows = db.execute(
        select(Recommendation.file_id)
        .join(UserFeedback, UserFeedback.target_id == Recommendation.id)
        .where(
            UserFeedback.user_id == user_id,
            UserFeedback.feedback_type == "recommendation",
            UserFeedback.comment == "hidden",
        )
    ).all()
    return {r[0] for r in rows}
