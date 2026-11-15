from datetime import UTC, datetime, timedelta

import jwt
from app.core.config import get_settings
from app.models.user import UserRole

from tests.test_auth import auth_header, setup_owner


def test_bearer_header_is_required_and_scheme_is_strict(auth_client):
    setup_owner(auth_client)
    for header in ({}, {"Authorization": "Basic abc"}, {"Authorization": "Bearer"}):
        response = auth_client.get("/api/v1/auth/me", headers=header)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "unauthorized"


def test_expired_token_is_rejected(auth_client):
    setup_owner(auth_client)
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": "1",
            "type": "access",
            "iat": datetime.now(UTC) - timedelta(minutes=10),
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    response = auth_client.get("/api/v1/auth/me", headers=auth_header(token))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_wrong_token_type_is_rejected(auth_client):
    owner = setup_owner(auth_client)
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": str(owner["user"]["id"]),
            "type": "refresh",
            "iat": datetime.now(UTC),
            "exp": datetime.now(UTC) + timedelta(minutes=10),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    response = auth_client.get("/api/v1/auth/me", headers=auth_header(token))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_algorithm_mismatch_is_rejected(auth_client):
    owner = setup_owner(auth_client)
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": str(owner["user"]["id"]),
            "type": "access",
            "role": UserRole.OWNER.value,
            "iat": datetime.now(UTC),
            "exp": datetime.now(UTC) + timedelta(minutes=10),
        },
        settings.jwt_secret.get_secret_value() + ("x" * 16),
        algorithm="HS384",
    )
    response = auth_client.get("/api/v1/auth/me", headers=auth_header(token))
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_access_token_contains_required_claims(auth_client):
    owner = setup_owner(auth_client)
    settings = get_settings()
    claims = jwt.decode(
        owner["access_token"],
        settings.jwt_secret.get_secret_value(),
        algorithms=[settings.jwt_algorithm],
    )
    assert claims["sub"] == str(owner["user"]["id"])
    assert claims["type"] == "access"
    assert claims["role"] == UserRole.OWNER.value
    assert claims["jti"]
    assert claims["exp"] > claims["iat"]
