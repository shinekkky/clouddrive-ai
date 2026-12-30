"""Home page composed endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import get_current_user_id
from backend.core.status import FeatureStatus
from backend.models.enums import FileStatus
from backend.models.event import UserEvent
from backend.models.file import File
from backend.schemas.file import FileOut
from backend.schemas.home import ActivityItem, AiDiscovery, HomeOverview
from backend.services import file_service

router = APIRouter(tags=["home"])


@router.get("/home", response_model=HomeOverview)
def home(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
) -> HomeOverview:
    recent_files = list(
        db.scalars(
            select(File)
            .where(File.user_id == user_id, File.status == FileStatus.ACTIVE.value)
            .order_by(File.last_accessed_at.desc().nullslast())
            .limit(limit)
        ).all()
    )
    recent_uploads = list(
        db.scalars(
            select(File)
            .where(File.user_id == user_id, File.status == FileStatus.ACTIVE.value)
            .order_by(File.created_at.desc())
            .limit(limit)
        ).all()
    )
    activity = list(
        db.scalars(
            select(UserEvent)
            .where(UserEvent.user_id == user_id)
            .order_by(UserEvent.occurred_at.desc())
            .limit(limit)
        ).all()
    )

    return HomeOverview(
        storage=file_service.storage_overview(db, user_id),
        recent_files=[FileOut.model_validate(f) for f in recent_files],
        recent_uploads=[FileOut.model_validate(f) for f in recent_uploads],
        recent_activity=[
            ActivityItem(id=e.id, event_name=e.event_name, page=e.page, occurred_at=e.occurred_at)
            for e in activity
        ],
        ai_discovery=AiDiscovery(
            status=FeatureStatus.NOT_IMPLEMENTED,
            note="AI 智能发现尚未实现，接入模型后展示相似/关联文件洞察。",
        ),
    )
