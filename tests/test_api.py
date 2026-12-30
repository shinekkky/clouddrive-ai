"""Integration tests against the FastAPI app (Round 2: real parsing + search)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.main import app
from benchmark import corpus

AUTH = {"Authorization": "Bearer test-token"}


def _client() -> TestClient:
    return TestClient(app)


def _upload_docx(c: TestClient, filename="自定义文档.docx", text="人工智能搜索的核心是语义匹配。"):
    from io import BytesIO

    from docx import Document

    d = Document()
    d.add_paragraph(text)
    buf = BytesIO()
    d.save(buf)
    return c.post(
        "/api/files/upload",
        files={"file": (filename, buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=AUTH,
    )


def test_health_and_status():
    with _client() as c:
        assert c.get("/health").status_code == 200
        features = {f["feature"]: f["status"] for f in c.get("/status").json()}
        for name in ("search.bm25", "search.vector", "search.hybrid", "search.rrf", "search.reranker", "embedding"):
            assert features[name] == "implemented", name


def test_home_has_corpus():
    with _client() as c:
        body = c.get("/api/home", headers=AUTH).json()
        assert body["storage"]["file_count"] >= 15


def test_search_bm25():
    with _client() as c:
        r = c.post("/api/search", json={"query": "巧克力蛋糕", "strategy": "bm25"}, headers=AUTH).json()
        assert r["status"] == "implemented"
        assert any("食谱" in h["file"]["name"] for h in r["hits"])


def test_search_vector_semantic():
    with _client() as c:
        r = c.post("/api/search", json={"query": "语义检索", "strategy": "vector"}, headers=AUTH).json()
        assert r["total"] >= 1
        assert r["hits"][0]["file"]["name"] == "向量检索与Embedding技术.docx"


def test_search_hybrid_rrf_reranker():
    with _client() as c:
        for strat in ("hybrid", "rrf", "reranker"):
            r = c.post("/api/search", json={"query": "混合检索", "strategy": strat}, headers=AUTH).json()
            assert r["status"] == "implemented"
            assert r["total"] >= 1, strat
            assert r["timings"], f"{strat} should report timings"


def test_search_file_type_filter_via_intent():
    with _client() as c:
        r = c.post("/api/search", json={"query": "pdf 机器学习", "strategy": "bm25"}, headers=AUTH).json()
        assert r["intent"]["file_type"] == "pdf"
        assert any(h["file"]["name"] == "机器学习入门指南.pdf" for h in r["hits"])


def test_upload_parse_search_download_e2e():
    with _client() as c:
        up = _upload_docx(c, "AI搜索说明.docx", "语义匹配与向量召回是核心能力。")
        assert up.status_code == 201
        file_id = up.json()["file"]["id"]
        assert up.json()["file"]["index_status"] in ("indexed", "parsed")

        r = c.post("/api/search", json={"query": "向量召回", "strategy": "bm25"}, headers=AUTH).json()
        assert any(h["file"]["id"] == file_id for h in r["hits"])

        dl = c.get(f"/api/files/{file_id}/download", headers=AUTH)
        assert dl.status_code == 200


def test_file_delete_cleans_chunks():
    with _client() as c:
        up = _upload_docx(c, "待删除文档.docx", "这个文档包含独特词组：紫金葫芦。")
        file_id = up.json()["file"]["id"]
        before = c.post("/api/search", json={"query": "紫金葫芦", "strategy": "bm25"}, headers=AUTH).json()
        assert before["total"] >= 1

        assert c.delete(f"/api/files/{file_id}", headers=AUTH).status_code == 204
        after = c.post("/api/search", json={"query": "紫金葫芦", "strategy": "bm25"}, headers=AUTH).json()
        assert after["total"] == 0


def test_multi_user_isolation():
    with _client() as c:
        up = _upload_docx(c, "隔离测试.docx", "私密内容标记词：天马流星。")
        assert up.status_code == 201
        other = c.get("/api/files", headers={"Authorization": "Bearer test-token", "X-User-Id": "user-b"})
        assert other.json()["total"] == 0


def test_organization_and_recommendation_still_work():
    with _client() as c:
        sug = c.get("/api/organization/suggestions", headers=AUTH).json()
        assert sug["status"] == "implemented"
        rec = c.get("/api/recommendations", headers=AUTH).json()
        assert rec["status"] == "implemented"


def test_assistant_answers_or_refuses():
    with _client() as c:
        r = c.post("/api/assistant/query", json={"query": "我的银行卡密码是多少？"}, headers=AUTH).json()
        assert r["status"] in ("answered", "refused")
        # A no-evidence question must refuse, not hallucinate a citation.
        if r["status"] == "refused":
            assert r["citations"] == []


def test_analytics_strategy_comparison():
    with _client() as c:
        r = c.get("/api/analytics/strategy-comparison", headers=AUTH).json()
        assert isinstance(r["items"], list)
