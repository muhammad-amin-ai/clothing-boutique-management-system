from collections.abc import Iterator

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def setup_sale(client: TestClient) -> tuple[str, int, int]:
    owner = client.post(
        "/api/v1/auth/setup",
        json={"email": "owner@example.com", "full_name": "Owner", "password": "owner-password-123"},
    )
    token = owner.json()["access_token"]
    headers = auth(token)
    department = client.post("/api/v1/departments", headers=headers, json={"code": "women", "name": "Women's"})
    category = client.post(
        "/api/v1/categories", headers=headers, json={"department_id": department.json()["id"], "name": "Dresses"}
    )
    product = client.post(
        "/api/v1/products", headers=headers, json={"category_id": category.json()["id"], "name": "Evening Dress"}
    )
    variant = client.post(
        f"/api/v1/products/{product.json()['id']}/variants",
        headers=headers,
        json={
            "size": "M",
            "color": "Black",
            "sku": "DRESS-BLACK-M",
            "purchase_price": "100.00",
            "selling_price": "200.00",
        },
    )
    customer = client.post(
        "/api/v1/customers", headers=headers, json={"name": "Invoice Customer", "email": "invoice@example.com"}
    )
    supplier = client.post("/api/v1/suppliers", headers=headers, json={"name": "Invoice Supplier"})
    client.post(
        "/api/v1/purchases",
        headers=headers,
        json={
            "supplier_id": supplier.json()["id"],
            "purchase_number": "PUR-INVOICE-1",
            "purchase_date": "2026-09-20",
            "items": [{"variant_id": variant.json()["id"], "quantity": 3, "unit_cost": "100.00"}],
        },
    )
    sale = client.post(
        "/api/v1/sales",
        headers=headers,
        json={
            "customer_id": customer.json()["id"],
            "sale_number": "SAL-INVOICE-1",
            "sale_date": "2026-09-20",
            "items": [
                {"variant_id": variant.json()["id"], "quantity": 2, "unit_price": "200.00", "discount_amount": "10.00"}
            ],
        },
    )
    assert sale.status_code == 201
    return token, sale.json()["id"], customer.json()["id"]


def invoice_client() -> Iterator[TestClient]:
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


import pytest


@pytest.fixture
def client() -> Iterator[TestClient]:
    yield from invoice_client()


def test_invoice_is_created_only_from_posted_sale_and_contains_snapshot(client: TestClient):
    token, sale_id, customer_id = setup_sale(client)
    headers = auth(token)
    response = client.post(
        "/api/v1/invoices",
        headers=headers,
        json={"sale_id": sale_id, "invoice_number": "INV-0001", "invoice_date": "2026-09-20", "notes": "Thank you"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["sale_id"] == sale_id
    assert body["customer_id"] == customer_id
    assert body["sale_number"] == "SAL-INVOICE-1"
    assert body["subtotal"] == "400.00"
    assert body["discount_total"] == "10.00"
    assert body["total_amount"] == "390.00"
    assert body["items"][0]["product_name"] == "Evening Dress"
    assert body["items"][0]["sku"] == "DRESS-BLACK-M"
    assert client.get(f"/api/v1/invoices/{body['id']}", headers=headers).status_code == 200
    assert client.get("/api/v1/invoices", headers=headers).json()["total"] == 1


def test_invoice_cannot_be_created_twice_for_one_sale_or_as_disconnected_record(client: TestClient):
    token, sale_id, _ = setup_sale(client)
    headers = auth(token)
    payload = {"sale_id": sale_id, "invoice_number": "INV-DUP", "invoice_date": "2026-09-20"}
    assert client.post("/api/v1/invoices", headers=headers, json=payload).status_code == 201
    duplicate_sale = client.post("/api/v1/invoices", headers=headers, json={**payload, "invoice_number": "INV-DUP-2"})
    assert duplicate_sale.status_code == 409
    missing_sale = client.post(
        "/api/v1/invoices",
        headers=headers,
        json={"sale_id": 999999, "invoice_number": "INV-MISSING", "invoice_date": "2026-09-20"},
    )
    assert missing_sale.status_code == 404
    assert client.get("/api/v1/invoices", headers=headers).json()["total"] == 1


def test_invoice_rejects_duplicate_number_and_staff_cannot_create(client: TestClient):
    token, sale_id, _ = setup_sale(client)
    headers = auth(token)
    first = client.post(
        "/api/v1/invoices",
        headers=headers,
        json={"sale_id": sale_id, "invoice_number": "INV-UNIQUE", "invoice_date": "2026-09-20"},
    )
    assert first.status_code == 201
    duplicate_number = client.post(
        "/api/v1/invoices",
        headers=headers,
        json={"sale_id": sale_id, "invoice_number": "INV-UNIQUE", "invoice_date": "2026-09-20"},
    )
    assert duplicate_number.status_code == 409
    staff = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "email": "invoice-staff@example.com",
            "full_name": "Staff",
            "password": "staff-password-123",
            "role": "staff",
        },
    )
    assert staff.status_code == 201
    staff_token = client.post(
        "/api/v1/auth/login", json={"email": "invoice-staff@example.com", "password": "staff-password-123"}
    ).json()["access_token"]
    denied = client.post(
        "/api/v1/invoices",
        headers=auth(staff_token),
        json={"sale_id": sale_id, "invoice_number": "INV-STAFF", "invoice_date": "2026-09-20"},
    )
    assert denied.status_code == 403


def test_invoice_pdf_is_printable_and_retrievable(client: TestClient):
    token, sale_id, _ = setup_sale(client)
    headers = auth(token)
    invoice = client.post(
        "/api/v1/invoices",
        headers=headers,
        json={"sale_id": sale_id, "invoice_number": "INV-PDF", "invoice_date": "2026-09-20"},
    )
    assert invoice.status_code == 201
    pdf = client.get(f"/api/v1/invoices/{invoice.json()['id']}/pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")
    assert pdf.content.endswith(b"%%EOF\n")
    assert len(pdf.content) > 1000
