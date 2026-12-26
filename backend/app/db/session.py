"""Database engine, session factory, and FastAPI dependency."""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_settings = get_settings()
_database_url = _settings.effective_database_url

# SQLite needs a special flag for use across threads (tests / local default).
_connect_args = (
    {"check_same_thread": False} if _database_url.startswith("sqlite") else {}
)

engine = create_engine(
    _database_url,
    connect_args=_connect_args,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db() -> Generator[Session, None, None]:
    """Yield a request-scoped session, ensuring it is always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def add_missing_columns(bind: Engine) -> None:
    """Bring databases made before workspaces existed up to date.

    ``create_all`` only creates missing tables, so an existing install needs the
    new column added. Every library already there belongs to the local user.
    """
    columns = {c["name"] for c in inspect(bind).get_columns("libraries")}
    if "workspace" not in columns:
        with bind.begin() as conn:
            conn.execute(
                text(
                    "ALTER TABLE libraries ADD COLUMN workspace "
                    "VARCHAR(64) NOT NULL DEFAULT 'local'"
                )
            )
            conn.execute(
                text("CREATE INDEX ix_libraries_workspace ON libraries (workspace)")
            )


def init_db() -> None:
    """Create the local data dir + tables for the MVP (Alembic in production)."""
    # Import models so they register on the metadata before create_all.
    from app import models  # noqa: F401
    from app.db.base import Base

    _settings.ensure_data_dir()
    Base.metadata.create_all(bind=engine)
    add_missing_columns(engine)
