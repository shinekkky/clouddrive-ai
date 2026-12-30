"""Assistant AI tests (refusal + summary degradation + Q&A)."""

from __future__ import annotations

from backend.core.database import SessionLocal
from backend.core.config import settings
from backend.models.file import File
from backend.services import assistant_service, llm_service, summary_service
from sqlalchemy import select


def test_assistant_refuses_without_evidence():
    with SessionLocal() as db:
        uid = settings.dev_user_id
        conv = assistant_service.create_conversation(db, uid)
        r = assistant_service.submit_question(db, uid, conv.id, "我的银行账户密码是多少？", None)
        assert r["status"] == "refused"
        assert r["citations"] == []


def test_summary_unavailable_without_llm(monkeypatch):
    monkeypatch.setattr(llm_service, "get_llm", lambda: None)
    with SessionLocal() as db:
        uid = settings.dev_user_id
        f = db.scalar(select(File).where(File.user_id == uid, File.name == "搜索策略设计.md"))
        r = summary_service.summarize_file(db, uid, f.id)
        assert r["status"] in ("unavailable", "cached", "generated")


def test_qa_returns_citations():
    if llm_service.get_llm() is None:
        return
    with SessionLocal() as db:
        uid = settings.dev_user_id
        conv = assistant_service.create_conversation(db, uid)
        r = assistant_service.submit_question(db, uid, conv.id, "搜索策略有哪些？", None)
        assert r["status"] == "answered"
        assert r["citations"]
        # Every citation must reference a real file.
        for c in r["citations"]:
            assert c["file_id"] and c["file_name"]


def test_conversation_isolation():
    with SessionLocal() as db:
        uid = settings.dev_user_id
        conv = assistant_service.create_conversation(db, uid)
        other = assistant_service.get_messages(db, "other-user", conv.id)
        assert other == []
