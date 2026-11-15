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
def inventory_client() -> Iterator[TestClient]:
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


def headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def setup_inventory(client: TestClient) -> tuple[str, int]:
    owner = client.post(
        "/api/v1/auth/setup",
        json={"email": "owner@example.com", "full_name": "Boutique Owner", "password": "owner-password-123"},
    )
    token = owner.json()["access_token"]
    auth = headers(token)
    department = client.post("/api/v1/departments", headers=auth, json={"code": "women", "name": "Women's"})
    category = client.post(
        "/api/v1/categories", headers=auth, json={"department_id": department.json()["id"], "name": "Kurtis"}
    )
    product = client.post(
        "/api/v1/products", headers=auth, json={"category_id": category.json()["id"], "name": "Cotton Kurti"}
    )
    variant = client.post(
        f"/api/v1/products/{product.json()['id']}/variants",
        headers=auth,
        json={
            "size": "M",
            "color": "Black",
            "sku": "KURTI-BLACK-M",
            "purchase_price": "100.00",
            "selling_price": "200.00",
            "low_stock_threshold": 3,
        },
    )
    assert variant.status_code == 201
    return token, variant.json()["id"]


def post_movement(
    client: TestClient, token: str, variant_id: int, movement_type: str, quantity: int, unit_cost: str | None = None
):
    payload = {"movement_type": movement_type, "quantity": quantity, "notes": "Phase 5 test"}
    if unit_cost is not None:
        payload["unit_cost"] = unit_cost
    return client.post(f"/api/v1/inventory/{variant_id}/movements", headers=headers(token), json=payload)


def test_inventory_requires_authentication(inventory_client: TestClient):
    assert inventory_client.get("/api/v1/inventory").status_code == 401
    assert inventory_client.get("/api/v1/inventory/dashboard").status_code == 401


def test_opening_stock_adjustments_and_wac_are_traceable(inventory_client: TestClient):
    token, variant_id = setup_inventory(inventory_client)
    opening = post_movement(inventory_client, token, variant_id, "opening_stock", 10, "100.00")
    assert opening.status_code == 201
    inbound = post_movement(inventory_client, token, variant_id, "adjustment_in", 5, "120.00")
    assert inbound.status_code == 201
    outbound = post_movement(inventory_client, token, variant_id, "adjustment_out", 4)
    assert outbound.status_code == 201

    detail = inventory_client.get(f"/api/v1/inventory/{variant_id}", headers=headers(token))
    assert detail.status_code == 200
    body = detail.json()
    assert body["current_stock"] == 11
    assert body["average_cost"] == "106.67"
    assert body["is_low_stock"] is False
    assert body["is_out_of_stock"] is False
    assert len(body["movements"]) == 3

    filtered = inventory_client.get(
        "/api/v1/inventory", headers=headers(token), params={"department": "women", "search": "KURTI-BLACK-M"}
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["current_stock"] == 11


def test_all_movement_types_and_negative_stock_protection(inventory_client: TestClient):
    token, variant_id = setup_inventory(inventory_client)
    assert post_movement(inventory_client, token, variant_id, "opening_stock", 5, "100.00").status_code == 201
    assert post_movement(inventory_client, token, variant_id, "purchase", 2, "200.00").status_code == 201
    assert post_movement(inventory_client, token, variant_id, "sale", 1).status_code == 201
    assert post_movement(inventory_client, token, variant_id, "sale_return", 1, "150.00").status_code == 201
    assert post_movement(inventory_client, token, variant_id, "purchase_return", 1).status_code == 201
    assert post_movement(inventory_client, token, variant_id, "adjustment_in", 1, "150.00").status_code == 201
    assert post_movement(inventory_client, token, variant_id, "adjustment_out", 1).status_code == 201
    insufficient = post_movement(inventory_client, token, variant_id, "sale", 100)
    assert insufficient.status_code == 422
    assert insufficient.json()["error"]["code"] == "business_rule_violation"
    detail = inventory_client.get(f"/api/v1/inventory/{variant_id}", headers=headers(token))
    assert detail.json()["current_stock"] == 6
    assert len(detail.json()["movements"]) == 7


def test_low_stock_out_of_stock_and_dashboard_metrics(inventory_client: TestClient):
    token, variant_id = setup_inventory(inventory_client)
    assert post_movement(inventory_client, token, variant_id, "opening_stock", 2, "100.00").status_code == 201
    low_stock = inventory_client.get("/api/v1/inventory", headers=headers(token), params={"low_stock": True})
    assert low_stock.status_code == 200
    assert low_stock.json()["total"] == 1
    assert low_stock.json()["items"][0]["is_low_stock"] is True
    assert post_movement(inventory_client, token, variant_id, "sale", 2).status_code == 201
    out_of_stock = inventory_client.get("/api/v1/inventory", headers=headers(token), params={"out_of_stock": True})
    assert out_of_stock.status_code == 200
    assert out_of_stock.json()["items"][0]["is_out_of_stock"] is True
    dashboard = inventory_client.get("/api/v1/inventory/dashboard", headers=headers(token))
    assert dashboard.status_code == 200
    assert dashboard.json()["out_of_stock_variants"] == 1
    assert dashboard.json()["women_units"] == 0


def test_only_owner_admin_manager_can_post_inventory_movements(inventory_client: TestClient):
    owner_token, variant_id = setup_inventory(inventory_client)
    staff = inventory_client.post(
        "/api/v1/users",
        headers=headers(owner_token),
        json={"email": "staff@example.com", "full_name": "Staff", "password": "staff-password-123", "role": "staff"},
    )
    assert staff.status_code == 201
    staff_token = inventory_client.post(
        "/api/v1/auth/login", json={"email": "staff@example.com", "password": "staff-password-123"}
    ).json()["access_token"]
    denied = post_movement(inventory_client, staff_token, variant_id, "opening_stock", 1, "100.00")
    assert denied.status_code == 403
    assert inventory_client.get(f"/api/v1/inventory/{variant_id}", headers=headers(staff_token)).status_code == 200
