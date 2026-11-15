import os
from pathlib import Path
from unittest.mock import MagicMock

# Must run before the app is imported so settings pick these up.
os.environ["APP_ENV"] = "testing"
os.environ.setdefault("TRUSTED_HOSTS", "testserver,localhost,127.0.0.1")
_ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
if "DB_PASSWORD" not in os.environ and not _ROOT_ENV.exists():
    # CI / fresh checkout without a .env: unit tests never connect to MySQL.
    os.environ["DB_PASSWORD"] = "unit-test-placeholder"
if "JWT_SECRET" not in os.environ:
    os.environ["JWT_SECRET"] = "unit-test-jwt-secret-that-is-long-enough"

import pytest
from app.db.base import Base
from app.db.session import get_db
from app.main import app, create_app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def fake_db():
    """A stand-in DB session so unit tests never need a real database."""
    return MagicMock(spec=Session)


@pytest.fixture
def client_with_fake_db(fake_db):
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def fresh_app():
    """A new app instance so tests can add their own routes without polluting the real one."""
    return create_app()


@pytest.fixture
def auth_client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()
