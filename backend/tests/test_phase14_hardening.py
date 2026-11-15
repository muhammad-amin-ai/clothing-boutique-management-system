import pytest
from app.core.config import Settings
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError


def _settings(**overrides) -> Settings:
    values = {
        "app_env": "testing",
        "jwt_secret": SecretStr("test-secret-that-is-long-enough-0123456789"),
        "db_password": SecretStr("test-password"),
        "trusted_hosts": "testserver,localhost,127.0.0.1",
    }
    values.update(overrides)
    return Settings(**values)


def test_production_rejects_http_cors_origin():
    with pytest.raises(ValidationError, match="Production CORS origins must use HTTPS"):
        _settings(app_env="production", cors_origins="http://admin.example.com", trusted_hosts="admin.example.com")


def test_production_rejects_placeholder_credentials():
    with pytest.raises(ValidationError, match="JWT_SECRET must be replaced"):
        _settings(
            app_env="production",
            jwt_secret=SecretStr("replace-with-a-long-random-secret-0123456789"),
            cors_origins="https://admin.example.com",
            trusted_hosts="admin.example.com",
        )


def test_liveness_has_security_headers_and_request_id(client: TestClient):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"
    assert response.headers["Cache-Control"] == "no-store"


def test_oversized_request_is_rejected_before_route_handling(client: TestClient):
    response = client.post(
        "/api/v1/health",
        headers={"Content-Length": str(1_048_577), "Content-Type": "application/json"},
        content=b"{}",
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "request_too_large"


def test_untrusted_host_is_rejected(client: TestClient):
    response = client.get("/api/v1/health", headers={"Host": "attacker.example"})
    assert response.status_code == 400
