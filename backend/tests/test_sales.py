from collections.abc import Iterator

import pytest
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool


def headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def setup_catalog(client: TestClient) -> tuple[str, int, int, int]:
    owner = client.post(
        "/api/v1/auth/setup",
        json={"email": "owner@example.com", "full_name": "Owner", "password": "owner-password-123"},
    )
    token = owner.json()["access_token"]
    auth = headers(token)
    department = client.post("/api/v1/departments", headers=auth, json={"code": "women", "name": "Women's"})
    category = client.post(
        "/api/v1/categories", headers=auth, json={"department_id": department.json()["id"], "name": "Dresses"}
    )
    product = client.post(
        "/api/v1/products", headers=auth, json={"category_id": category.json()["id"], "name": "Evening Dress"}
    )
    variant = client.post(
        f"/api/v1/products/{product.json()['id']}/variants",
        headers=auth,
        json={
            "size": "M",
            "color": "Black",
            "sku": "DRESS-BLACK-M",
            "purchase_price": "100.00",
            "selling_price": "200.00",
        },
    )
    customer = client.post("/api/v1/customers", headers=auth, json={"name": "Test customer"})
    assert customer.status_code == 201
    return token, variant.json()["id"], product.json()["id"], customer.json()["id"]


def receive_stock(client: TestClient, token: str, variant_id: int, quantity: int = 5, unit_cost: str = "100.00") -> int:
    auth = headers(token)
    supplier = client.post(
        "/api/v1/suppliers",
        headers=auth,
        json={"name": f"Supplier {variant_id}-{quantity}-{unit_cost.replace('.', '')}"},
    )
    assert supplier.status_code == 201
    purchase = client.post(
        "/api/v1/purchases",
        headers=auth,
        json={
            "supplier_id": supplier.json()["id"],
            "purchase_number": f"PUR-{variant_id}-{quantity}-{unit_cost.replace('.', '')}",
            "purchase_date": "2026-09-20",
            "items": [{"variant_id": variant_id, "quantity": quantity, "unit_cost": unit_cost}],
        },
    )
    assert purchase.status_code == 201
    return purchase.json()["id"]


@pytest.fixture
def sales_client() -> Iterator[TestClient]:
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


def test_sale_posts_totals_reduces_only_exact_variant_and_snapshots_wac(sales_client: TestClient):
    token, variant_id, product_id, customer_id = setup_catalog(sales_client)
    auth = headers(token)
    second_variant = sales_client.post(
        f"/api/v1/products/{product_id}/variants",
        headers=auth,
        json={
            "size": "L",
            "color": "Black",
            "sku": "DRESS-BLACK-L",
            "purchase_price": "100.00",
            "selling_price": "210.00",
        },
    )
    assert second_variant.status_code == 201
    second_variant_id = second_variant.json()["id"]
    receive_stock(sales_client, token, variant_id, 5)
    receive_stock(sales_client, token, second_variant_id, 7)
    sale = sales_client.post(
        "/api/v1/sales",
        headers=auth,
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-0001",
            "sale_date": "2026-09-20",
            "items": [{"variant_id": variant_id, "quantity": 2, "unit_price": "200.00", "discount_amount": "10.00"}],
        },
    )
    assert sale.status_code == 201
    body = sale.json()
    assert body["subtotal"] == "400.00"
    assert body["discount_total"] == "10.00"
    assert body["total_amount"] == "390.00"
    assert body["items"][0]["cost_snapshot"] == "100.00"
    assert body["items"][0]["line_total"] == "390.00"
    first_inventory = sales_client.get(f"/api/v1/inventory/{variant_id}", headers=auth).json()
    second_inventory = sales_client.get(f"/api/v1/inventory/{second_variant_id}", headers=auth).json()
    assert first_inventory["current_stock"] == 3
    assert second_inventory["current_stock"] == 7
    sale_movement = next(movement for movement in first_inventory["movements"] if movement["movement_type"] == "sale")
    assert sale_movement["sale_id"] == body["id"]
    assert sale_movement["sale_item_id"] == body["items"][0]["id"]
    assert sale_movement["unit_cost"] == "100.00"
    detail = sales_client.get(f"/api/v1/sales/{body['id']}", headers=auth)
    assert detail.status_code == 200
    assert detail.json()["customer_is_walk_in"] is False
    history = sales_client.get("/api/v1/sales", headers=auth)
    assert history.json()["total"] == 1


def test_sale_rejects_insufficient_stock_without_creating_sale_or_movement(sales_client: TestClient):
    token, variant_id, _, customer_id = setup_catalog(sales_client)
    auth = headers(token)
    receive_stock(sales_client, token, variant_id, 2)

    response = sales_client.post(
        "/api/v1/sales",
        headers=auth,
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-NO-STOCK",
            "sale_date": "2026-09-20",
            "items": [{"variant_id": variant_id, "quantity": 3, "unit_price": "200.00", "discount_amount": "0.00"}],
        },
    )
    assert response.status_code == 422
    assert sales_client.get("/api/v1/sales", headers=auth).json()["total"] == 0
    inventory = sales_client.get(f"/api/v1/inventory/{variant_id}", headers=auth).json()
    assert inventory["current_stock"] == 2
    assert all(movement["movement_type"] != "sale" for movement in inventory["movements"])


def test_sale_invalid_later_line_rolls_back_before_any_sale_or_stock_change(sales_client: TestClient):
    token, variant_id, _, customer_id = setup_catalog(sales_client)
    auth = headers(token)
    receive_stock(sales_client, token, variant_id, 5)

    response = sales_client.post(
        "/api/v1/sales",
        headers=auth,
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-ROLLBACK",
            "sale_date": "2026-09-20",
            "items": [
                {"variant_id": variant_id, "quantity": 2, "unit_price": "200.00", "discount_amount": "0.00"},
                {"variant_id": 999999, "quantity": 1, "unit_price": "200.00", "discount_amount": "0.00"},
            ],
        },
    )
    assert response.status_code == 404
    assert sales_client.get("/api/v1/sales", headers=auth).json()["total"] == 0
    inventory = sales_client.get(f"/api/v1/inventory/{variant_id}", headers=auth).json()
    assert inventory["current_stock"] == 5
    assert all(movement["movement_type"] != "sale" for movement in inventory["movements"])


def test_sale_preserves_historical_wac_snapshot_after_later_purchase(sales_client: TestClient):
    token, variant_id, _, customer_id = setup_catalog(sales_client)
    auth = headers(token)
    receive_stock(sales_client, token, variant_id, 4, "100.00")

    first = sales_client.post(
        "/api/v1/sales",
        headers=auth,
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-WAC-1",
            "sale_date": "2026-09-20",
            "items": [{"variant_id": variant_id, "quantity": 1, "unit_price": "200.00", "discount_amount": "0.00"}],
        },
    )
    assert first.status_code == 201
    receive_stock(sales_client, token, variant_id, 1, "200.00")
    assert sales_client.get(f"/api/v1/inventory/{variant_id}", headers=auth).json()["average_cost"] == "125.00"
    second = sales_client.post(
        "/api/v1/sales",
        headers=auth,
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-WAC-2",
            "sale_date": "2026-09-20",
            "items": [{"variant_id": variant_id, "quantity": 1, "unit_price": "200.00", "discount_amount": "0.00"}],
        },
    )
    assert second.status_code == 201
    assert first.json()["items"][0]["cost_snapshot"] == "100.00"
    assert second.json()["items"][0]["cost_snapshot"] == "125.00"


def test_duplicate_sale_number_and_staff_posting_are_rejected(sales_client: TestClient):
    token, variant_id, _, customer_id = setup_catalog(sales_client)
    auth = headers(token)
    receive_stock(sales_client, token, variant_id, 5)

    payload = {
        "customer_id": customer_id,
        "sale_number": "SAL-DUP",
        "sale_date": "2026-09-20",
        "items": [{"variant_id": variant_id, "quantity": 1, "unit_price": "200.00", "discount_amount": "0.00"}],
    }
    assert sales_client.post("/api/v1/sales", headers=auth, json=payload).status_code == 201
    assert sales_client.post("/api/v1/sales", headers=auth, json=payload).status_code == 409
    staff = sales_client.post(
        "/api/v1/users",
        headers=auth,
        json={"email": "staff@example.com", "full_name": "Staff", "password": "staff-password-123", "role": "staff"},
    )
    assert staff.status_code == 201
    staff_token = sales_client.post(
        "/api/v1/auth/login", json={"email": "staff@example.com", "password": "staff-password-123"}
    ).json()["access_token"]
    denied = sales_client.post(
        "/api/v1/sales", headers=headers(staff_token), json={**payload, "sale_number": "SAL-STAFF"}
    )
    assert denied.status_code == 403


def test_commit_failure_rolls_back_sale_and_stock_movement(sales_client: TestClient, monkeypatch: pytest.MonkeyPatch):
    token, variant_id, _, customer_id = setup_catalog(sales_client)
    auth = headers(token)
    receive_stock(sales_client, token, variant_id, 5)

    original_commit = Session.commit
    state = {"failed": False}

    def fail_once(session: Session):
        if not state["failed"]:
            state["failed"] = True
            raise RuntimeError("simulated sale commit failure")
        return original_commit(session)

    monkeypatch.setattr(Session, "commit", fail_once)
    response = sales_client.post(
        "/api/v1/sales",
        headers=auth,
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-COMMIT-FAIL",
            "sale_date": "2026-09-20",
            "items": [{"variant_id": variant_id, "quantity": 2, "unit_price": "200.00", "discount_amount": "0.00"}],
        },
    )
    assert response.status_code == 500
    assert sales_client.get("/api/v1/sales", headers=auth).json()["total"] == 0
    assert sales_client.get(f"/api/v1/inventory/{variant_id}", headers=auth).json()["current_stock"] == 5
