from collections.abc import Iterator

import pytest
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from tests.test_sales import headers, setup_catalog


@pytest.fixture
def reports_client() -> Iterator[TestClient]:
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


def setup_reporting_data(client: TestClient):
    token, variant_id, _, customer_id = setup_catalog(client)
    auth = headers(token)
    supplier = client.post(
        "/api/v1/suppliers",
        headers=auth,
        json={
            "name": "Reports Supplier",
            "contact_person": "A. Supplier",
            "phone": "03000000000",
            "email": "reports@example.com",
            "address": "Lahore",
            "notes": None,
            "is_active": True,
        },
    )
    assert supplier.status_code == 201, supplier.text
    supplier_id = supplier.json()["id"]
    purchase = client.post(
        "/api/v1/purchases",
        headers=auth,
        json={
            "supplier_id": supplier_id,
            "purchase_number": "PUR-REPORTS-1",
            "purchase_date": "2026-09-20",
            "items": [{"variant_id": variant_id, "quantity": 5, "unit_cost": "300.00"}],
            "notes": None,
        },
    )
    assert purchase.status_code == 201, purchase.text
    sale = client.post(
        "/api/v1/sales",
        headers=auth,
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-REPORTS-1",
            "sale_date": "2026-09-20",
            "items": [{"variant_id": variant_id, "quantity": 2, "unit_price": "500.00", "discount_amount": "0.00"}],
            "notes": None,
        },
    )
    assert sale.status_code == 201, sale.text
    invoice = client.post(
        "/api/v1/invoices",
        headers=auth,
        json={"sale_id": sale.json()["id"], "invoice_number": "INV-REPORTS-1", "invoice_date": "2026-09-20"},
    )
    assert invoice.status_code == 201, invoice.text
    payment = client.post(
        f"/api/v1/invoices/{invoice.json()['id']}/payments",
        headers=auth,
        json={
            "payment_date": "2026-09-20",
            "amount": "1000.00",
            "payment_method": "cash",
            "idempotency_key": "reports-payment-1",
        },
    )
    assert payment.status_code == 201, payment.text
    return token


def test_reports_overview_calculates_financial_summary_and_department_inventory(reports_client: TestClient):
    token = setup_reporting_data(reports_client)
    response = reports_client.get(
        "/api/v1/reports/overview?preset=custom&start_date=2026-09-20&end_date=2026-09-20", headers=headers(token)
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["summary"]["sales_count"] == 1
    assert body["summary"]["sales_revenue"] == "1000.00"
    assert body["summary"]["purchases_total"] == "1500.00"
    assert body["summary"]["payments_total"] == "1000.00"
    assert body["summary"]["cogs"] == "600.00"
    assert body["summary"]["gross_profit"] == "400.00"
    assert body["summary"]["gross_margin_percent"] == "40.00"
    assert body["summary"]["inventory_units"] == 3
    assert body["trends"][0]["sales_revenue"] == "1000.00"
    assert body["inventory_by_department"][0]["department"] == "Women's"


def test_reports_support_presets_pagination_and_all_categories(reports_client: TestClient):
    token = setup_reporting_data(reports_client)
    auth = headers(token)
    for preset in ("today", "this_week", "this_month"):
        response = reports_client.get(f"/api/v1/reports/overview?preset={preset}", headers=auth)
        assert response.status_code == 200, response.text
    for report_name in (
        "sales",
        "purchases",
        "inventory",
        "stock-movements",
        "women-inventory",
        "men-inventory",
        "customers",
        "suppliers",
        "invoices",
        "payments",
    ):
        response = reports_client.get(
            f"/api/v1/reports/{report_name}?preset=custom&start_date=2026-09-20&end_date=2026-09-20&limit=1&offset=0",
            headers=auth,
        )
        assert response.status_code == 200, f"{report_name}: {response.text}"
        body = response.json()
        assert body["report"] == report_name
        assert body["limit"] == 1
        assert body["offset"] == 0
        assert body["total"] >= len(body["items"])
    paged = reports_client.get(
        "/api/v1/reports/sales?preset=custom&start_date=2026-09-20&end_date=2026-09-20&limit=1&offset=1", headers=auth
    )
    assert paged.status_code == 200
    assert paged.json()["items"] == []


def test_custom_report_requires_dates_and_authentication(reports_client: TestClient):
    missing_dates = reports_client.get("/api/v1/reports/overview?preset=custom")
    assert missing_dates.status_code == 401
    token, *_ = setup_catalog(reports_client)
    response = reports_client.get("/api/v1/reports/overview?preset=custom", headers=headers(token))
    assert response.status_code == 422
    assert "require both" in response.json()["error"]["message"]
