"""Quick end-to-end smoke test (no pytest required).

Run from the repo root with the venv activated:
    python scripts/smoke_test.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

from backend.main import app


def main() -> None:
    with TestClient(app) as client:
        headers = {"Authorization": "Bearer dev-token-change-me"}

        print(f"health         {client.get('/health').status_code}")
        print(f"status         features={len(client.get('/status').json())}")

        home = client.get("/api/home", headers=headers).json()
        print(f"home           files={home['storage']['file_count']}")

        for strat, q in [
            ("bm25", "巧克力蛋糕"),
            ("vector", "语义检索"),
            ("hybrid", "混合检索"),
            ("rrf", "混合检索"),
            ("reranker", "Transformer 原理"),
        ]:
            r = client.post("/api/search", json={"query": q, "strategy": strat}, headers=headers).json()
            top = [h["file"]["name"] for h in r["hits"][:2]]
            print(f"search[{strat:<9}] '{q}' total={r['total']} top={top} t={r['timings']}")

        an = client.get("/api/analytics/strategy-comparison", headers=headers).json()
        print(f"analytics      strategies={len(an['items'])}")


if __name__ == "__main__":
    main()
