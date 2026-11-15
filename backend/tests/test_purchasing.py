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


def setup_catalog(client: TestClient) -> tuple[str, int, int]:
    owner = client.post(
        "/api/v1/auth/setup",
        json={"email": "owner@example.com", "full_name": "Owner", "password": "owner-password-123"},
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
        },
    )
    return token, variant.json()["id"], product.json()["id"]


@pytest.fixture
def purchasing_client() -> Iterator[TestClient]:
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


def test_supplier_and_purchase_update_variant_wac_and_history(purchasing_client: TestClient):
    token, variant_id, _ = setup_catalog(purchasing_client)
    auth = headers(token)
    supplier = purchasing_client.post(
        "/api/v1/suppliers", headers=auth, json={"name": "Reliable Textiles", "phone": "+92 300 1234567"}
    )
    assert supplier.status_code == 201
    supplier_id = supplier.json()["id"]
    purchase = purchasing_client.post(
        "/api/v1/purchases",
        headers=auth,
        json={
            "supplier_id": supplier_id,
            "purchase_number": "PUR-0001",
            "purchase_date": "2026-09-20",
            "items": [{"variant_id": variant_id, "quantity": 10, "unit_cost": "100.00"}],
        },
    )
    assert purchase.status_code == 201
    assert purchase.json()["total_amount"] == "1000.00"
    assert purchase.json()["items"][0]["unit_cost"] == "100.00"
    detail = purchasing_client.get(f"/api/v1/inventory/{variant_id}", headers=auth)
    assert detail.json()["current_stock"] == 10
    assert detail.json()["average_cost"] == "100.00"
    movement = detail.json()["movements"][0]
    assert movement["purchase_id"] == purchase.json()["id"]
    assert movement["purchase_item_id"] == purchase.json()["items"][0]["id"]
    later = purchasing_client.post(
        "/api/v1/purchases",
        headers=auth,
        json={
            "supplier_id": supplier_id,
            "purchase_number": "PUR-0002",
            "purchase_date": "2026-09-21",
            "items": [{"variant_id": variant_id, "quantity": 5, "unit_cost": "120.00"}],
        },
    )
    assert later.status_code == 201
    assert purchasing_client.get(f"/api/v1/inventory/{variant_id}", headers=auth).json()["average_cost"] == "106.67"
    history = purchasing_client.get(f"/api/v1/suppliers/{supplier_id}/purchases", headers=auth)
    assert history.status_code == 200
    assert history.json()["total"] == 2


def test_purchase_validation_and_duplicate_number_do_not_create_partial_records(purchasing_client: TestClient):
    token, variant_id, _ = setup_catalog(purchasing_client)
    auth = headers(token)
    supplier = purchasing_client.post("/api/v1/suppliers", headers=auth, json={"name": "Supplier One"})
    supplier_id = supplier.json()["id"]
    payload = {
        "supplier_id": supplier_id,
        "purchase_number": "PUR-DUP",
        "purchase_date": "2026-09-20",
        "items": [{"variant_id": variant_id, "quantity": 2, "unit_cost": "50.00"}],
    }
    assert purchasing_client.post("/api/v1/purchases", headers=auth, json=payload).status_code == 201
    duplicate = purchasing_client.post("/api/v1/purchases", headers=auth, json=payload)
    assert duplicate.status_code == 409
    assert purchasing_client.get("/api/v1/purchases", headers=auth).json()["total"] == 1
    assert purchasing_client.get(f"/api/v1/inventory/{variant_id}", headers=auth).json()["current_stock"] == 2


def test_invalid_later_line_rolls_back_before_any_purchase_or_inventory_write(purchasing_client: TestClient):
    token, variant_id, _ = setup_catalog(purchasing_client)
    auth = headers(token)
    supplier = purchasing_client.post("/api/v1/suppliers", headers=auth, json={"name": "Rollback Textiles"})
    supplier_id = supplier.json()["id"]
    response = purchasing_client.post(
        "/api/v1/purchases",
        headers=auth,
        json={
            "supplier_id": supplier_id,
            "purchase_number": "PUR-ROLLBACK-INVALID",
            "purchase_date": "2026-09-20",
            "items": [
                {"variant_id": variant_id, "quantity": 4, "unit_cost": "100.00"},
                {"variant_id": 999999, "quantity": 3, "unit_cost": "120.00"},
            ],
        },
    )
    assert response.status_code == 404
    assert purchasing_client.get("/api/v1/purchases", headers=auth).json()["total"] == 0
    inventory = purchasing_client.get(f"/api/v1/inventory/{variant_id}", headers=auth).json()
    assert inventory["current_stock"] == 0
    assert inventory["average_cost"] == "0.00"
    assert inventory["movements"] == []


def test_commit_failure_rolls_back_all_multi_line_purchase_changes(
    purchasing_client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    token, variant_id, product_id = setup_catalog(purchasing_client)
    auth = headers(token)
    second_variant = purchasing_client.post(
        f"/api/v1/products/{product_id}/variants",
        headers=auth,
        json={
            "size": "L",
            "color": "Black",
            "sku": "KURTI-BLACK-L",
            "purchase_price": "100.00",
            "selling_price": "200.00",
        },
    )
    assert second_variant.status_code == 201
    second_variant_id = second_variant.json()["id"]
    supplier = purchasing_client.post("/api/v1/suppliers", headers=auth, json={"name": "Commit Failure Textiles"})
    supplier_id = supplier.json()["id"]
    original_commit = Session.commit
    state = {"failed": False}

    def fail_once(session: Session):
        if not state["failed"]:
            state["failed"] = True
            raise RuntimeError("simulated purchase commit failure")
        return original_commit(session)

    monkeypatch.setattr(Session, "commit", fail_once)
    response = purchasing_client.post(
        "/api/v1/purchases",
        headers=auth,
        json={
            "supplier_id": supplier_id,
            "purchase_number": "PUR-ROLLBACK-COMMIT",
            "purchase_date": "2026-09-20",
            "items": [
                {"variant_id": variant_id, "quantity": 4, "unit_cost": "100.00"},
                {"variant_id": second_variant_id, "quantity": 3, "unit_cost": "120.00"},
            ],
        },
    )
    assert response.status_code == 500
    assert purchasing_client.get("/api/v1/purchases", headers=auth).json()["total"] == 0
    for checked_variant_id in (variant_id, second_variant_id):
        inventory = purchasing_client.get(f"/api/v1/inventory/{checked_variant_id}", headers=auth).json()
        assert inventory["current_stock"] == 0
        assert inventory["average_cost"] == "0.00"
        assert inventory["movements"] == []
