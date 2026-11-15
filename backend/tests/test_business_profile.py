from collections.abc import Iterator

import pytest
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@pytest.fixture
def profile_client() -> Iterator[TestClient]:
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
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()


def setup_owner(client: TestClient) -> str:
    response = client.post(
        "/api/v1/auth/setup",
        json={"email": "owner@example.com", "full_name": "Boutique Owner", "password": "owner-password-123"},
    )
    assert response.status_code == 201
    return response.json()["access_token"]


def headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def profile_payload(**overrides):
    return {
        "business_name": "Luxe Threads Boutique",
        "business_type": "Clothing Boutique",
        "logo_url": "https://example.com/logo.png",
        "phone": "+92 300 1234567",
        "email": "hello@luxethreads.example",
        "address": "12 Main Street, Lahore",
        "currency": "PKR",
        "timezone": "Asia/Karachi",
        **overrides,
    }


def test_business_profile_requires_authentication(profile_client: TestClient):
    response = profile_client.get("/api/v1/business-profile")
    assert response.status_code == 401


def test_owner_can_update_and_read_business_profile(profile_client: TestClient):
    token = setup_owner(profile_client)
    response = profile_client.put(
        "/api/v1/business-profile",
        headers=headers(token),
        json=profile_payload(),
    )
    assert response.status_code == 200
    assert response.json()["business_name"] == "Luxe Threads Boutique"
    assert response.json()["currency"] == "PKR"

    read = profile_client.get("/api/v1/business-profile", headers=headers(token))
    assert read.status_code == 200
    assert read.json()["email"] == "hello@luxethreads.example"
    assert read.json()["logo_url"] == "https://example.com/logo.png"


def test_admin_can_update_but_manager_can_only_read(profile_client: TestClient):
    owner_token = setup_owner(profile_client)
    admin = profile_client.post(
        "/api/v1/users",
        headers=headers(owner_token),
        json={
            "email": "admin@example.com",
            "full_name": "Boutique Admin",
            "password": "admin-password-123",
            "role": "admin",
        },
    )
    assert admin.status_code == 201
    manager = profile_client.post(
        "/api/v1/users",
        headers=headers(owner_token),
        json={
            "email": "manager@example.com",
            "full_name": "Boutique Manager",
            "password": "manager-password-123",
            "role": "manager",
        },
    )
    assert manager.status_code == 201
    admin_token = profile_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "admin-password-123"},
    ).json()["access_token"]
    manager_token = profile_client.post(
        "/api/v1/auth/login",
        json={"email": "manager@example.com", "password": "manager-password-123"},
    ).json()["access_token"]

    assert (
        profile_client.put(
            "/api/v1/business-profile",
            headers=headers(admin_token),
            json=profile_payload(business_name="Luxe Threads Admin Office"),
        ).status_code
        == 200
    )
    assert profile_client.get("/api/v1/business-profile", headers=headers(manager_token)).status_code == 200
    assert (
        profile_client.put(
            "/api/v1/business-profile",
            headers=headers(manager_token),
            json=profile_payload(),
        ).status_code
        == 403
    )


def test_business_profile_validation_rejects_invalid_values(profile_client: TestClient):
    token = setup_owner(profile_client)
    invalid_currency = profile_client.put(
        "/api/v1/business-profile",
        headers=headers(token),
        json=profile_payload(currency="US"),
    )
    assert invalid_currency.status_code == 422

    invalid_phone = profile_client.put(
        "/api/v1/business-profile",
        headers=headers(token),
        json=profile_payload(phone="not a phone!"),
    )
    assert invalid_phone.status_code == 422
