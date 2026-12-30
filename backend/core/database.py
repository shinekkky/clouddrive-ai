"""Database engine, session factory and table bootstrap.

Uses SQLAlchemy 2.0. Defaults to SQLite for a zero-config local run; switch
`DATABASE_URL` to PostgreSQL for production. All models share one declarative
base so `create_all` bootstraps the full schema for local development.
"""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.core.config import settings


class Base(DeclarativeBase):
    pass


def _engine_kwargs(url: str) -> dict:
    if url.startswith("sqlite"):
        return {"connect_args": {"check_same_thread": False}}
    return {"pool_pre_ping": True}


engine = create_engine(settings.database_url, **_engine_kwargs(settings.database_url))
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding a request-scoped session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables and seed dev data. Idempotent."""
    # Import models so they register on Base.metadata before create_all.
    from backend import models  # noqa: F401
    from backend.seed import seed_dev_data

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_dev_data(db)
