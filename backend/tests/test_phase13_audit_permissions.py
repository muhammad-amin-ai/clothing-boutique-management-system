from collections.abc import Iterator

import pytest
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def phase13_client() -> Iterator[TestClient]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        db = factory()
        db.info["request_id"] = "phase13-test-request"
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
        json={"email": "phase13-owner@example.com", "full_name": "Phase 13 Owner", "password": "owner-password-123"},
    )
    assert response.status_code == 201, response.text
    return response.json()["access_token"]


def create_user(client: TestClient, owner_token: str, email: str, role: str) -> tuple[int, str]:
    response = client.post(
        "/api/v1/users",
        headers=auth(owner_token),
        json={"email": email, "full_name": role.title(), "password": f"{role}-password-123", "role": role},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    login = client.post("/api/v1/auth/login", json={"email": email, "password": f"{role}-password-123"})
    assert login.status_code == 200, login.text
    return body["id"], login.json()["access_token"]


def test_mutations_create_audit_records_and_owner_admin_can_read(phase13_client: TestClient):
    owner = setup_owner(phase13_client)
    staff_id, staff = create_user(phase13_client, owner, "phase13-staff@example.com", "staff")
    admin_id, admin = create_user(phase13_client, owner, "phase13-admin@example.com", "admin")

    profile = phase13_client.put(
        "/api/v1/business-profile",
        headers=auth(owner),
        json={
            "business_name": "Audited Boutique",
            "business_type": "Clothing Boutique",
            "currency": "PKR",
            "timezone": "Asia/Karachi",
        },
    )
    assert profile.status_code == 200, profile.text

    response = phase13_client.get("/api/v1/audit-logs?limit=100", headers=auth(owner))
    assert response.status_code == 200, response.text
    actions = [item["action"] for item in response.json()["items"]]
    assert "user.created" in actions
    assert "business_profile.updated" in actions
    assert response.json()["total"] >= 4
    assert all(item["request_id"] == "phase13-test-request" for item in response.json()["items"])
    assert staff_id > 0 and admin_id > 0 and admin

    assert phase13_client.get("/api/v1/audit-logs", headers=auth(staff)).status_code == 403
    assert phase13_client.get("/api/v1/audit-logs", headers=auth(admin)).status_code == 200


def test_user_updates_enforce_hierarchy_and_are_audited(phase13_client: TestClient):
    owner = setup_owner(phase13_client)
    admin_id, admin = create_user(phase13_client, owner, "phase13-admin@example.com", "admin")
    staff_id, _ = create_user(phase13_client, owner, "phase13-staff@example.com", "staff")

    forbidden = phase13_client.put(
        f"/api/v1/users/{admin_id}",
        headers=auth(admin),
        json={"full_name": "Changed Admin", "role": "owner", "is_active": True},
    )
    assert forbidden.status_code == 403, forbidden.text

    updated = phase13_client.put(
        f"/api/v1/users/{staff_id}",
        headers=auth(owner),
        json={"full_name": "Inactive Staff", "role": "staff", "is_active": False},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["is_active"] is False

    logs = phase13_client.get("/api/v1/audit-logs?action=user.updated", headers=auth(owner))
    assert logs.status_code == 200, logs.text
    assert logs.json()["total"] == 1
    assert logs.json()["items"][0]["entity_id"] == str(staff_id)


def test_last_active_owner_cannot_be_demoted_or_deactivated(phase13_client: TestClient):
    owner = setup_owner(phase13_client)
    owner_id = phase13_client.get("/api/v1/auth/me", headers=auth(owner)).json()["id"]
    for payload in (
        {"full_name": "Phase 13 Owner", "role": "manager", "is_active": True},
        {"full_name": "Phase 13 Owner", "role": "owner", "is_active": False},
    ):
        response = phase13_client.put(f"/api/v1/users/{owner_id}", headers=auth(owner), json=payload)
        assert response.status_code == 403, response.text


def test_staff_cannot_read_financial_reports_but_manager_can(phase13_client: TestClient):
    owner = setup_owner(phase13_client)
    _, staff = create_user(phase13_client, owner, "phase13-staff@example.com", "staff")
    _, manager = create_user(phase13_client, owner, "phase13-manager@example.com", "manager")

    for path in ("/api/v1/reports/overview", "/api/v1/reports/sales", "/api/v1/financial-reports/gross-profit"):
        assert phase13_client.get(path, headers=auth(staff)).status_code == 403
        assert phase13_client.get(path, headers=auth(manager)).status_code == 200


def test_audit_failure_rolls_back_with_user_mutation(phase13_client: TestClient, monkeypatch: pytest.MonkeyPatch):
    owner = setup_owner(phase13_client)

    original_commit = Session.commit
    failed = False

    def fail_once(session):
        nonlocal failed
        if not failed:
            failed = True
            raise RuntimeError("simulated commit failure")
        return original_commit(session)

    monkeypatch.setattr(Session, "commit", fail_once)
    response = phase13_client.post(
        "/api/v1/users",
        headers=auth(owner),
        json={
            "email": "rollback@example.com",
            "full_name": "Rollback User",
            "password": "rollback-password-123",
            "role": "staff",
        },
    )
    assert response.status_code == 500
