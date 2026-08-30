import os
import tempfile

# Every test (including anything TestClient boots via the app's real startup
# event) shares this one temp-file DB rather than ":memory:" — a fresh
# ":memory:" sqlite connection is a *distinct* empty database each time it's
# opened, which silently breaks the Celery tasks (they open their own
# SessionLocal()) even though the "real" engine and the tasks' engine are the
# *same* SQLAlchemy object. A temp file sidesteps that entirely.
_TEST_DB_FD, _TEST_DB_PATH = tempfile.mkstemp(suffix=".db")
os.close(_TEST_DB_FD)
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_TEST_DB_PATH}")
os.environ.setdefault("TIKTOK_PROVIDER", "mock")
os.environ.setdefault("CELERY_TASK_ALWAYS_EAGER", "true")
# Small population so scan-driven tests run in well under a second.
os.environ.setdefault("MAX_CREATORS_PER_NICHE", "20")
os.environ.setdefault("MAX_VIDEOS_PER_CREATOR", "20")

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture()
def db_session():
    """An isolated in-memory DB for unit-style tests that call service
    functions directly (not through the HTTP API)."""
    from app.database.session import Base

    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture(scope="session")
def client():
    """A TestClient against the real app, backed by the shared temp-file DB
    (see module docstring above) — used for true end-to-end HTTP tests."""
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
