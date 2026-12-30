"""Idempotent development seed data.

Creates the dev user and uploads the shared benchmark corpus (18 real documents
across txt/md/docx/xlsx/pptx/pdf). Uploads go through the real parse → chunk →
embed pipeline, so the seeded files are fully searchable.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.models.user import User
from backend.services import file_service


def seed_dev_data(db: Session) -> None:
    user = db.get(User, settings.dev_user_id)
    if user is not None:
        return  # already seeded

    db.add(
        User(
            id=settings.dev_user_id,
            email="dev@clouddrive.local",
            name="Dev User",
            storage_quota_bytes=15 * 1024**3,
            storage_used_bytes=0,
        )
    )
    db.commit()

    from benchmark.corpus import iter_documents

    for doc in iter_documents():
        file_service.upload_file(db, settings.dev_user_id, doc.filename, doc.data, doc.mime_type)

    # Round 3 demo files — versions / duplicates / similar pairs.
    _demo_files = [
        ("项目计划_v1.txt", "text/plain", "项目计划 v1：第一阶段完成需求分析，第二阶段完成原型设计，第三阶段上线。"),
        ("项目计划_v2.txt", "text/plain", "项目计划 v2：第一阶段完成需求分析，第二阶段完成原型设计与开发，第三阶段上线并推广。"),
        ("演示文档A.txt", "text/plain", "这是一份演示重复文件的内容，用于验证内容哈希去重能力。"),
        ("演示文档B.txt", "text/plain", "这是一份演示重复文件的内容，用于验证内容哈希去重能力。"),
        ("机器学习概述.txt", "text/plain", "机器学习是人工智能的分支，通过数据训练模型进行预测与分类。"),
        ("人工智能基础.txt", "text/plain", "机器学习属于人工智能领域，利用数据训练模型完成预测和分类任务。"),
    ]
    for name, mime, content in _demo_files:
        file_service.upload_file(db, settings.dev_user_id, name, content.encode("utf-8"), mime)
