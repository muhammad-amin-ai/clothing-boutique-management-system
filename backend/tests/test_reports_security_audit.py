from collections.abc import Iterator

import pytest
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from tests.test_reports import setup_reporting_data


def headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def security_client() -> Iterator[TestClient]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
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


def login(client: TestClient, email: str, password: str) -> str:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def create_user(client: TestClient, owner_token: str, role: str) -> str:
    email = f"report-{role}@example.com"
    password = f"{role}-password-123"
    response = client.post(
        "/api/v1/users",
        headers=headers(owner_token),
        json={"email": email, "full_name": f"Report {role}", "password": password, "role": role},
    )
    assert response.status_code == 201, response.text
    return login(client, email, password)


def test_report_endpoints_require_authentication_and_bound_pagination(security_client: TestClient):
    client = security_client
    for path in ("/api/v1/reports/overview", "/api/v1/reports/sales", "/api/v1/reports/payments"):
        response = client.get(path)
        assert response.status_code == 401, (path, response.text)
        assert client.get(path, headers=headers("not-a-token")).status_code == 401

    owner_response = client.post(
        "/api/v1/auth/setup",
        json={"email": "report-owner@example.com", "full_name": "Report Owner", "password": "owner-password-123"},
    )
    assert owner_response.status_code == 201, owner_response.text
    token = owner_response.json()["access_token"]
    for limit in (0, 101):
        response = client.get(f"/api/v1/reports/sales?limit={limit}", headers=headers(token))
        assert response.status_code == 422, response.text
    assert client.get("/api/v1/reports/not-a-report", headers=headers(token)).status_code == 422


def test_financial_reports_require_manager_or_higher_and_surface_is_read_only(security_client: TestClient):
    client = security_client
    owner_token = setup_reporting_data(client)
    tokens = {"owner": owner_token}
    for role in ("admin", "manager", "staff"):
        tokens[role] = create_user(client, owner_token, role)

    for role, token in tokens.items():
        overview = client.get("/api/v1/reports/overview?preset=this_month", headers=headers(token))
        detail = client.get("/api/v1/reports/sales?preset=this_month&limit=1", headers=headers(token))
        expected = 403 if role == "staff" else 200
        assert overview.status_code == expected, (role, overview.text)
        assert detail.status_code == expected, (role, detail.text)
        assert client.post("/api/v1/reports/overview", headers=headers(token)).status_code == 405


def test_reports_remain_global_for_authorized_users_without_tenant_boundary(security_client: TestClient):
    client = security_client
    owner_token = setup_reporting_data(client)
    second_user_token = create_user(client, owner_token, "staff")

    owner_view = client.get("/api/v1/reports/overview?preset=this_month", headers=headers(owner_token))
    second_user_view = client.get("/api/v1/reports/overview?preset=this_month", headers=headers(second_user_token))
    assert owner_view.status_code == 200
    assert second_user_view.status_code == 403
