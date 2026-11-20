import os

# Must be set BEFORE importing app modules, because settings read env at import time.
os.environ["DATABASE_URL"] = (
    "postgresql://smartcomrade_user:smartcomrade_password@localhost:5432/smartcomrade_test"
)
# Disable external side effects during tests
os.environ["EMAIL_PROVIDER"] = "console"
os.environ["SMS_PROVIDER"] = "console"
os.environ["AI_ENABLED"] = "False"
os.environ["RATE_LIMIT_ENABLED"] = "False"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from alembic import command
from alembic.config import Config

from app.main import app
from app.database import get_db  # adjust import to match your project

TEST_DATABASE_URL = os.environ["DATABASE_URL"]

engine = create_engine(TEST_DATABASE_URL, future=True)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@pytest.fixture(scope="session", autouse=True)
def prepare_database():
    """Run Alembic migrations once per test session against the test DB."""
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", TEST_DATABASE_URL)
    command.upgrade(cfg, "head")
    yield
    # Optional: leave schema in place for debugging; drop with `command.downgrade(cfg, "base")`


@pytest.fixture
def db_session():
    """Give each test a clean transaction that is rolled back afterwards."""
    connection = engine.connect()
    trans = connection.begin()
    session = TestingSessionLocal(bind=connection)
    try:
        yield session
    finally:
        session.close()
        trans.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    """TestClient whose get_db dependency uses the rolled-back session."""

    def _get_test_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _get_test_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()