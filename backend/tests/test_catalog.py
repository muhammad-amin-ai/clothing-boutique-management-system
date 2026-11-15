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
def catalog_client() -> Iterator[TestClient]:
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


def create_catalog(client: TestClient, token: str) -> tuple[int, int]:
    women = client.post(
        "/api/v1/departments",
        headers=headers(token),
        json={"code": "women", "name": "Women's"},
    )
    men = client.post(
        "/api/v1/departments",
        headers=headers(token),
        json={"code": "men", "name": "Men's"},
    )
    assert women.status_code == 201
    assert men.status_code == 201
    category = client.post(
        "/api/v1/categories",
        headers=headers(token),
        json={"department_id": women.json()["id"], "name": "Kurtis"},
    )
    assert category.status_code == 201
    return category.json()["id"], women.json()["id"]


def test_catalog_requires_authentication(catalog_client: TestClient):
    assert catalog_client.get("/api/v1/departments").status_code == 401
    assert catalog_client.get("/api/v1/products").status_code == 401


def test_owner_can_create_product_and_variant_and_filter_by_department(catalog_client: TestClient):
    token = setup_owner(catalog_client)
    category_id, department_id = create_catalog(catalog_client, token)
    product = catalog_client.post(
        "/api/v1/products",
        headers=headers(token),
        json={"category_id": category_id, "name": "Premium Cotton Kurti", "description": "Breathable cotton"},
    )
    assert product.status_code == 201
    product_id = product.json()["id"]
    variant = catalog_client.post(
        f"/api/v1/products/{product_id}/variants",
        headers=headers(token),
        json={
            "size": "M",
            "color": "Black",
            "sku": "kurti-black-m",
            "barcode": "8901234567890",
            "purchase_price": "3000.00",
            "selling_price": "5000.00",
        },
    )
    assert variant.status_code == 201
    assert variant.json()["sku"] == "KURTI-BLACK-M"
    assert variant.json()["purchase_price"] == "3000.00"

    filtered = catalog_client.get(
        "/api/v1/products",
        headers=headers(token),
        params={"search": "cotton", "department": "women"},
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["variants"][0]["color"] == "Black"

    categories = catalog_client.get(
        "/api/v1/categories", headers=headers(token), params={"department_id": department_id}
    )
    assert categories.status_code == 200
    assert [category["name"] for category in categories.json()] == ["Kurtis"]


def test_catalog_rejects_duplicate_sku_and_invalid_prices(catalog_client: TestClient):
    token = setup_owner(catalog_client)
    category_id, _ = create_catalog(catalog_client, token)
    product = catalog_client.post(
        "/api/v1/products", headers=headers(token), json={"category_id": category_id, "name": "Cotton Shirt"}
    )
    product_id = product.json()["id"]
    first = {
        "size": "M",
        "color": "White",
        "sku": "SHIRT-WHITE-M",
        "purchase_price": "1000.00",
        "selling_price": "2200.00",
    }
    assert (
        catalog_client.post(f"/api/v1/products/{product_id}/variants", headers=headers(token), json=first).status_code
        == 201
    )
    duplicate = catalog_client.post(
        f"/api/v1/products/{product_id}/variants",
        headers=headers(token),
        json={**first, "color": "Blue"},
    )
    assert duplicate.status_code == 409
    invalid = catalog_client.post(
        f"/api/v1/products/{product_id}/variants",
        headers=headers(token),
        json={**first, "sku": "NEGATIVE", "purchase_price": "-1.00"},
    )
    assert invalid.status_code == 422


def test_manager_can_manage_catalog_but_staff_is_read_only(catalog_client: TestClient):
    owner_token = setup_owner(catalog_client)
    _manager = catalog_client.post(
        "/api/v1/users",
        headers=headers(owner_token),
        json={
            "email": "manager@example.com",
            "full_name": "Manager",
            "password": "manager-password-123",
            "role": "manager",
        },
    )
    _staff = catalog_client.post(
        "/api/v1/users",
        headers=headers(owner_token),
        json={"email": "staff@example.com", "full_name": "Staff", "password": "staff-password-123", "role": "staff"},
    )
    manager_token = catalog_client.post(
        "/api/v1/auth/login", json={"email": "manager@example.com", "password": "manager-password-123"}
    ).json()["access_token"]
    staff_token = catalog_client.post(
        "/api/v1/auth/login", json={"email": "staff@example.com", "password": "staff-password-123"}
    ).json()["access_token"]
    created = catalog_client.post(
        "/api/v1/departments", headers=headers(manager_token), json={"code": "women", "name": "Women's"}
    )
    assert created.status_code == 201
    denied = catalog_client.post(
        "/api/v1/categories",
        headers=headers(staff_token),
        json={"department_id": created.json()["id"], "name": "Dresses"},
    )
    assert denied.status_code == 403
    assert catalog_client.get("/api/v1/departments", headers=headers(staff_token)).status_code == 200
