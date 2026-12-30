"""AI organization tests (rule fallback + similarity/version/suggestions)."""

from __future__ import annotations

from backend.core.database import SessionLocal
from backend.core.config import settings
from backend.models.file import File
from backend.services import (
    classification_service,
    similarity_service,
    suggestion_service,
    tag_service,
)
from backend.services import llm_service
from sqlalchemy import select


def test_rule_classification_fallback(monkeypatch):
    monkeypatch.setattr(llm_service, "get_llm", lambda: None)
    monkeypatch.setattr(llm_service, "status", lambda: {"available": False, "model": "none", "provider": None})
    with SessionLocal() as db:
        f = db.scalar(select(File).where(File.user_id == settings.dev_user_id, File.name == "会议纪要-产品评审.txt"))
        cls = classification_service.classify_file(db, settings.dev_user_id, f)
        assert cls.source == "rule"
        assert cls.category == "工作办公"


def test_ai_classification_real():
    if llm_service.get_llm() is None:
        return
    with SessionLocal() as db:
        f = db.scalar(select(File).where(File.user_id == settings.dev_user_id, File.name == "机器学习入门指南.pdf"))
        cls = classification_service.classify_file(db, settings.dev_user_id, f)
        assert cls.source == "ai"
        assert cls.category


def test_similarity_and_versions():
    with SessionLocal() as db:
        result = similarity_service.detect_all(db, settings.dev_user_id)
        assert result["duplicates"]  # demo A/B files
        assert result["versions"]    # 项目计划_v1/v2
        version_group = result["versions"][0]
        names = {db.get(File, fid).name for fid in version_group.file_ids}
        assert "项目计划_v1.txt" in names and "项目计划_v2.txt" in names


def test_suggestions_generate_execute_undo():
    with SessionLocal() as db:
        uid = settings.dev_user_id
        suggestion_service.generate_suggestions(db, uid)
        sug = suggestion_service.list_suggestions(db, uid)
        assert sug

        # Execute a duplicate suggestion and undo it.
        dup = next((s for s in sug if s.suggestion_type == "duplicate"), None)
        if dup:
            op = suggestion_service.execute(db, uid, dup.id)
            assert op is not None
            suggestion_service.undo(db, uid, op.id)
            assert op.status == "undone"


def test_tag_normalization():
    assert tag_service.normalize_name("  Hello   World ") == "hello world"
    assert tag_service._canonical_type("主题") == "topic"
    assert tag_service._canonical_type("topic") == "topic"
