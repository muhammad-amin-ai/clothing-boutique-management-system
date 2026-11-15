"""Integration tests against a real MySQL 8 server.

They use TEST_DB_NAME (default ``boutique_test``), never the application database.
If MySQL is not reachable the whole module is skipped with the reason shown
(pytest runs with -ra), so a skip is never mistaken for a pass.
"""

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from app.core.config import get_settings
from app.db.session import create_db_engine, get_db
from app.main import app
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

pytestmark = pytest.mark.mysql

BACKEND_DIR = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def mysql_engine():
    settings = get_settings()
    engine = create_db_engine(settings.test_database_url, settings)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        engine.dispose()
        pytest.skip(f"MySQL test database not reachable ({type(exc).__name__}); see README section 'Start MySQL 8'.")
    yield engine
    engine.dispose()


def test_connects_to_mysql_8(mysql_engine):
    with mysql_engine.connect() as conn:
        version = conn.execute(text("SELECT VERSION()")).scalar_one()
    assert version.startswith("8."), version


def test_uses_dedicated_test_database(mysql_engine):
    settings = get_settings()
    with mysql_engine.connect() as conn:
        current = conn.execute(text("SELECT DATABASE()")).scalar_one()
    assert current == settings.test_db_name
    assert current != settings.db_name


def test_connection_uses_utf8mb4_and_utc(mysql_engine):
    with mysql_engine.connect() as conn:
        charset = conn.execute(text("SELECT @@character_set_connection")).scalar_one()
        tz = conn.execute(text("SELECT @@session.time_zone")).scalar_one()
    assert charset == "utf8mb4"
    assert tz == "+00:00"


def test_alembic_upgrade_and_downgrade(mysql_engine):
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    script = ScriptDirectory.from_config(cfg)
    head_rev = script.get_current_head()
    with mysql_engine.begin() as connection:
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "head")
        version = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        assert version == head_rev

        command.downgrade(cfg, "base")
        remaining = connection.execute(text("SELECT COUNT(*) FROM alembic_version")).scalar_one()
        assert remaining == 0


def test_database_health_endpoint_against_real_mysql(mysql_engine):
    from fastapi.testclient import TestClient

    TestSession = sessionmaker(bind=mysql_engine, autoflush=False, expire_on_commit=False)

    def override():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/health/db")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
