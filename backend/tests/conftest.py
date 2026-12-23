"""Test fixtures: in-memory SQLite DB + FastAPI client (no Postgres needed)."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.db.base import Base
from app.main import app

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _fresh_index_cache():
    """Each test gets a new in-memory DB, so start with an empty index cache."""
    from app.services.recommendation_service import clear_index_cache

    clear_index_cache()
    yield
    clear_index_cache()


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    # Instantiate without the context manager so the app lifespan (which would
    # create tables on the real engine) does not run; the db_session fixture
    # already provisions an isolated in-memory schema.
    app.dependency_overrides[get_db] = override_get_db
    c = TestClient(app)
    yield c
    app.dependency_overrides.clear()


@pytest.fixture
def rekordbox_xml() -> bytes:
    return (FIXTURES / "rekordbox_sample.xml").read_bytes()


@pytest.fixture
def serato_csv() -> bytes:
    return (FIXTURES / "serato_sample.csv").read_bytes()


@pytest.fixture
def serato_database() -> bytes:
    return (FIXTURES / "serato_database_v2").read_bytes()


@pytest.fixture
def serato_crate() -> bytes:
    return (FIXTURES / "serato_sample.crate").read_bytes()
