from collections.abc import Iterator

import pytest
from app.api.v1.endpoints import (
    audit,
    auth,
    business_profile,
    catalog,
    customer,
    financial,
    health,
    inventory,
    invoices,
    purchasing,
    reports,
    sales,
)
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.user import UserRole
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def role_client() -> Iterator[TestClient]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_db():
        db = factory()
        db.info["request_id"] = "role-matrix-test"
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


def setup_roles(client: TestClient) -> dict[str, str]:
    owner = client.post(
        "/api/v1/auth/setup",
        json={"email": "matrix-owner@example.com", "full_name": "Matrix Owner", "password": "owner-password-123"},
    )
    assert owner.status_code == 201, owner.text
    tokens = {"owner": owner.json()["access_token"]}
    for role in ("admin", "manager", "staff"):
        email = f"matrix-{role}@example.com"
        created = client.post(
            "/api/v1/users",
            headers=headers(tokens["owner"]),
            json={
                "email": email,
                "full_name": f"Matrix {role.title()}",
                "password": f"{role}-password-123",
                "role": role,
            },
        )
        assert created.status_code == 201, created.text
        login = client.post("/api/v1/auth/login", json={"email": email, "password": f"{role}-password-123"})
        assert login.status_code == 200, login.text
        tokens[role] = login.json()["access_token"]
    return tokens


def walk_dependencies(dependant):
    for child in dependant.dependencies:
        yield child
        yield from walk_dependencies(child)


def role_dependency_roles(route) -> set[UserRole]:
    for dependant in walk_dependencies(route.dependant):
        if getattr(dependant.call, "__name__", "") != "dependency":
            continue
        for cell in getattr(dependant.call, "__closure__", ()) or ():
            value = cell.cell_contents
            if isinstance(value, tuple) and value and all(isinstance(item, UserRole) for item in value):
                return set(value)
    return set()


def has_current_user_dependency(route) -> bool:
    return any(
        getattr(dependant.call, "__name__", "") == "get_current_user"
        for dependant in walk_dependencies(route.dependant)
    )


def all_routes():
    routers = [
        audit.router,
        auth.router,
        auth.users_router,
        business_profile.router,
        catalog.router,
        customer.router,
        financial.router,
        health.router,
        inventory.router,
        invoices.router,
        purchasing.router,
        reports.router,
        sales.router,
    ]
    for router in routers:
        yield from router.routes


def test_every_non_public_route_has_backend_authentication_and_mutations_have_roles():
    public = {
        ("/auth/setup", "POST"),
        ("/auth/login", "POST"),
        ("/health", "GET"),
        ("/health/db", "GET"),
        ("/health/live", "GET"),
        ("/health/ready", "GET"),
    }
    role_mutations = []
    for route in all_routes():
        methods = getattr(route, "methods", set())
        for method in methods:
            key = (route.path, method)
            if key in public:
                continue
            assert has_current_user_dependency(route), f"{method} {route.path} lacks backend authentication"
            if method in {"POST", "PUT", "PATCH", "DELETE"} and key != ("/auth/logout", "POST"):
                role_mutations.append(key)
                expected_roles = {
                    UserRole.OWNER,
                    UserRole.ADMIN,
                    UserRole.MANAGER,
                }
                if route.path.startswith("/users") or route.path == "/business-profile":
                    expected_roles = {UserRole.OWNER, UserRole.ADMIN}
                assert role_dependency_roles(route) == expected_roles, (
                    method,
                    route.path,
                    role_dependency_roles(route),
                )
    assert role_mutations


def test_all_roles_can_read_operational_lists_but_sensitive_surfaces_follow_matrix(role_client: TestClient):
    tokens = setup_roles(role_client)
    operational_lists = (
        "/api/v1/products",
        "/api/v1/inventory",
        "/api/v1/suppliers",
        "/api/v1/purchases",
        "/api/v1/customers",
        "/api/v1/sales",
        "/api/v1/invoices",
    )
    for role, token in tokens.items():
        for path in operational_lists:
            response = role_client.get(path, headers=headers(token))
            assert response.status_code == 200, (role, path, response.text)
        reports = role_client.get("/api/v1/reports/overview", headers=headers(token))
        financial_reports = role_client.get("/api/v1/financial-reports/gross-profit", headers=headers(token))
        expected_reports = 403 if role == "staff" else 200
        assert reports.status_code == expected_reports, (role, reports.text)
        assert financial_reports.status_code == expected_reports, (role, financial_reports.text)
        audit_response = role_client.get("/api/v1/audit-logs", headers=headers(token))
        assert audit_response.status_code == (200 if role in {"owner", "admin"} else 403), (role, audit_response.text)
        users = role_client.get("/api/v1/users", headers=headers(token))
        assert users.status_code == (200 if role in {"owner", "admin"} else 403), (role, users.text)


def test_staff_and_manager_cannot_mutate_admin_only_settings_or_users(role_client: TestClient):
    tokens = setup_roles(role_client)
    profile = {
        "business_name": "Matrix Boutique",
        "business_type": "Clothing Boutique",
        "currency": "PKR",
        "timezone": "Asia/Karachi",
    }
    for role in ("manager", "staff"):
        response = role_client.put("/api/v1/business-profile", headers=headers(tokens[role]), json=profile)
        assert response.status_code == 403, (role, response.text)
        response = role_client.post(
            "/api/v1/users",
            headers=headers(tokens[role]),
            json={
                "email": f"blocked-{role}@example.com",
                "full_name": "Blocked",
                "password": "blocked-password-123",
                "role": "staff",
            },
        )
        assert response.status_code == 403, (role, response.text)
