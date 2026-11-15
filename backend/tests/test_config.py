import pytest
from app.core.config import Settings
from pydantic import ValidationError
from sqlalchemy.engine import make_url


def make_settings(**overrides) -> Settings:
    values = {"db_password": "secret-pass", "jwt_secret": "unit-test-jwt-secret-that-is-at-least-32-bytes", **overrides}
    return Settings(_env_file=None, **values)


def test_defaults_are_sensible():
    s = make_settings()
    assert s.api_v1_prefix == "/api/v1"
    assert s.db_port == 3306
    assert s.cors_origin_list == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_db_password_is_required(monkeypatch):
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_password_is_not_exposed_in_repr():
    s = make_settings(db_password="hunter2-very-secret")
    assert "hunter2-very-secret" not in repr(s)
    assert "hunter2-very-secret" not in str(s)


def test_database_url_escapes_special_characters():
    password = "p@ss:w/rd#1"
    s = make_settings(db_password=password)
    url = s.database_url
    assert url.drivername == "mysql+pymysql"
    assert url.password == password
    assert url.query["charset"] == "utf8mb4"
    # Round trip through the string form used by Alembic offline mode.
    assert make_url(url.render_as_string(hide_password=False)).password == password


def test_test_database_url_uses_test_database_name():
    s = make_settings(db_name="app_db", test_db_name="app_test")
    assert s.database_url.database == "app_db"
    assert s.test_database_url.database == "app_test"


def test_test_database_must_differ_from_app_database():
    with pytest.raises(ValidationError):
        make_settings(db_name="same", test_db_name="same")


def test_cors_origins_are_parsed_and_trimmed():
    s = make_settings(cors_origins=" https://a.example , https://b.example ")
    assert s.cors_origin_list == ["https://a.example", "https://b.example"]


@pytest.mark.parametrize("bad", ["*", "https://*.example.com", "localhost:5173"])
def test_invalid_cors_origins_are_rejected(bad):
    with pytest.raises(ValidationError):
        make_settings(cors_origins=bad)


def test_debug_is_rejected_in_production():
    with pytest.raises(ValidationError):
        make_settings(app_env="production", debug=True)
    assert make_settings(app_env="production", debug=False, cors_origins="https://admin.example.com").is_production


def test_jwt_secret_requires_minimum_length():
    with pytest.raises(ValidationError):
        make_settings(jwt_secret="too-short")
