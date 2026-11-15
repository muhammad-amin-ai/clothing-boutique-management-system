from collections.abc import Iterator

import pytest
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.customer import Customer
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def customer_client() -> Iterator[TestClient]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with session_factory() as db:
        db.add(Customer(name="Walk-in Customer", is_walk_in=True, is_active=True))
        db.commit()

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


def setup_owner(client: TestClient) -> tuple[str, dict[str, str]]:
    response = client.post(
        "/api/v1/auth/setup",
        json={"email": "owner@example.com", "full_name": "Owner", "password": "owner-password-123"},
    )
    token = response.json()["access_token"]
    return token, headers(token)


def test_customer_profile_search_detail_and_history_foundation(customer_client: TestClient):
    _token, auth = setup_owner(customer_client)
    created = customer_client.post(
        "/api/v1/customers",
        headers=auth,
        json={"name": "Ayesha Khan", "phone": "+92 300 1112222", "email": "ayesha@example.com", "address": "Lahore"},
    )
    assert created.status_code == 201
    customer_id = created.json()["id"]
    assert created.json()["is_walk_in"] is False

    search = customer_client.get("/api/v1/customers", headers=auth, params={"search": "1112222"})
    assert search.status_code == 200
    assert search.json()["total"] == 1
    assert search.json()["items"][0]["name"] == "Ayesha Khan"

    detail = customer_client.get(f"/api/v1/customers/{customer_id}", headers=auth)
    assert detail.status_code == 200
    assert detail.json()["history"] == {"sales": [], "invoices": [], "purchases": []}

    updated = customer_client.put(
        f"/api/v1/customers/{customer_id}",
        headers=auth,
        json={
            "name": "Ayesha Khan Updated",
            "phone": None,
            "email": None,
            "address": None,
            "notes": "VIP",
            "is_active": True,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Ayesha Khan Updated"


def test_customer_validation_and_soft_deactivation(customer_client: TestClient):
    _, auth = setup_owner(customer_client)
    invalid = customer_client.post("/api/v1/customers", headers=auth, json={"name": "A", "email": "not-an-email"})
    assert invalid.status_code == 422
    created = customer_client.post("/api/v1/customers", headers=auth, json={"name": "Temporary Customer"})
    customer_id = created.json()["id"]
    deactivated = customer_client.put(
        f"/api/v1/customers/{customer_id}", headers=auth, json={"name": "Temporary Customer", "is_active": False}
    )
    assert deactivated.status_code == 200
    assert customer_client.get("/api/v1/customers", headers=auth).json()["total"] == 1
    assert (
        customer_client.get("/api/v1/customers", headers=auth, params={"include_inactive": True}).json()["total"] == 2
    )


def test_walk_in_customer_is_available_and_cannot_be_renamed_or_deactivated(customer_client: TestClient):
    _, auth = setup_owner(customer_client)
    walk_in = customer_client.get("/api/v1/customers/walk-in", headers=auth)
    assert walk_in.status_code == 200
    assert walk_in.json()["is_walk_in"] is True
    walk_in_id = walk_in.json()["id"]
    response = customer_client.put(
        f"/api/v1/customers/{walk_in_id}", headers=auth, json={"name": "Renamed Walk-in", "is_active": False}
    )
    assert response.status_code == 422, response.text
    unchanged = customer_client.get(f"/api/v1/customers/{walk_in_id}", headers=auth)
    assert unchanged.json()["name"] == "Walk-in Customer"
    assert unchanged.json()["is_active"] is True


def test_staff_can_read_customers_but_cannot_create_them(customer_client: TestClient):
    _token, auth = setup_owner(customer_client)
    created_user = customer_client.post(
        "/api/v1/users",
        headers=auth,
        json={"email": "staff@example.com", "full_name": "Staff", "password": "staff-password-123", "role": "staff"},
    )
    assert created_user.status_code == 201
    login = customer_client.post(
        "/api/v1/auth/login", json={"email": "staff@example.com", "password": "staff-password-123"}
    )
    staff_auth = headers(login.json()["access_token"])
    assert customer_client.get("/api/v1/customers", headers=staff_auth).status_code == 200
    assert (
        customer_client.post("/api/v1/customers", headers=staff_auth, json={"name": "Not Allowed"}).status_code == 403
    )
