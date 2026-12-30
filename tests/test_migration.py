"""Database migration tests: old DB → upgrade → data intact."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

REPO = Path(__file__).resolve().parent.parent


def _alembic(db: str, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{db}"}
    r = subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", *args],
        env=env, capture_output=True, text=True, cwd=str(REPO),
    )
    assert r.returncode == 0, f"alembic {' '.join(args)} failed:\n{r.stderr}"
    return r


def _seed_old_data(db: str) -> None:
    from backend.models.assistant import AssistantConversation, AssistantMessage
    from backend.models.file import File, FileChunk, Folder
    from backend.models.organization import OrganizationOperation
    from backend.models.search import SearchLog
    from backend.models.user import User

    engine = create_engine(f"sqlite:///{db}")
    with Session(engine) as s:
        s.add(User(id="u1", email="a@b.c", name="User", storage_quota_bytes=100, storage_used_bytes=0))
        s.add(Folder(id="d1", user_id="u1", name="folder"))
        s.add(File(id="f1", user_id="u1", name="report.txt", mime_type="text/plain", file_type="document", size_bytes=10, version=1, status="active", index_status="indexed", is_favorite=False))
        s.add(FileChunk(id="c1", file_id="f1", chunk_index=0, text="hello world", token_count=2, source="text", source_position=1, chunking_strategy="paragraph", chunk_size=500, overlap=50, text_hash="h1"))
        s.add(SearchLog(id="s1", user_id="u1", query="test", query_type="keyword", strategy="bm25", result_count=1, zero_result=False, latency_ms=10))
        s.add(AssistantConversation(id="conv1", user_id="u1", title="c"))
        s.add(AssistantMessage(id="m1", conversation_id="conv1", role="user", content="hi", refused=False))
        s.add(OrganizationOperation(id="o1", user_id="u1", operation_type="classify", targets={"file_id": "f1"}, status="applied"))
        s.commit()


def test_migration_preserves_data(tmp_path):
    db = str(tmp_path / "old.db")

    # 1. Build the OLD schema (round 3 baseline, before evaluation_runs).
    _alembic(db, "upgrade", "34e2df40b916")
    _seed_old_data(db)

    conn = sqlite3.connect(db)
    assert conn.execute("select count(*) from files").fetchone()[0] == 1
    assert conn.execute("select count(*) from file_chunks").fetchone()[0] == 1
    assert conn.execute("select name from sqlite_master where type='table' and name='evaluation_runs'").fetchone() is None
    conn.close()

    # 2. Upgrade to head (adds evaluation_runs).
    _alembic(db, "upgrade", "head")

    # 3. Data intact + new table present + version stamped.
    conn = sqlite3.connect(db)
    assert conn.execute("select count(*) from files").fetchone()[0] == 1
    assert conn.execute("select count(*) from file_chunks").fetchone()[0] == 1
    assert conn.execute("select count(*) from search_logs").fetchone()[0] == 1
    assert conn.execute("select count(*) from assistant_messages").fetchone()[0] == 1
    assert conn.execute("select count(*) from organization_operations").fetchone()[0] == 1
    assert conn.execute("select name from sqlite_master where type='table' and name='evaluation_runs'").fetchone() is not None
    assert conn.execute("select version_num from alembic_version").fetchone()[0] == "0002add_eval"
    conn.close()


def test_fresh_upgrade_head(tmp_path):
    db = str(tmp_path / "fresh.db")
    _alembic(db, "upgrade", "head")
    conn = sqlite3.connect(db)
    tables = {r[0] for r in conn.execute("select name from sqlite_master where type='table'")}
    assert "evaluation_runs" in tables and "file_chunks" in tables
    conn.close()
