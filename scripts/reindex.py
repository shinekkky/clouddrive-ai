"""Re-build the search index for all files of the dev user.

Usage (from repo root, venv activated):
    python scripts/reindex.py

Re-parses + re-chunks + re-embeds every active file. Use after changing the
embedding model or chunking configuration.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.core.config import settings
from backend.core.database import SessionLocal, init_db
from backend.services import file_service


def main() -> None:
    init_db()
    with SessionLocal() as db:
        n = file_service.reindex_all(db, settings.dev_user_id)
    print(f"reindexed {n} files")


if __name__ == "__main__":
    main()
