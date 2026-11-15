from collections.abc import Iterator

import pytest
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from tests.test_sales import headers, receive_stock, setup_catalog


@pytest.fixture
def pipeline_client() -> Iterator[TestClient]:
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


def test_purchase_to_payment_to_gross_profit_pipeline(pipeline_client: TestClient):
    token, variant_id, _, customer_id = setup_catalog(pipeline_client)
    auth = headers(token)

    purchase_id = receive_stock(pipeline_client, token, variant_id, quantity=10, unit_cost="300.00")
    assert purchase_id > 0
    inventory = pipeline_client.get(f"/api/v1/inventory/{variant_id}", headers=auth)
    assert inventory.status_code == 200
    assert inventory.json()["current_stock"] == 10
    assert inventory.json()["average_cost"] == "300.00"

    sale = pipeline_client.post(
        "/api/v1/sales",
        headers=auth,
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-FINANCIAL-PIPELINE",
            "sale_date": "2026-09-20",
            "items": [{"variant_id": variant_id, "quantity": 2, "unit_price": "500.00", "discount_amount": "0.00"}],
        },
    )
    assert sale.status_code == 201, sale.text
    sale_body = sale.json()
    assert sale_body["total_amount"] == "1000.00"
    assert sale_body["items"][0]["cost_snapshot"] == "300.00"
    assert pipeline_client.get(f"/api/v1/inventory/{variant_id}", headers=auth).json()["current_stock"] == 8

    invoice = pipeline_client.post(
        "/api/v1/invoices",
        headers=auth,
        json={"sale_id": sale_body["id"], "invoice_number": "INV-FINANCIAL-PIPELINE", "invoice_date": "2026-09-20"},
    )
    assert invoice.status_code == 201, invoice.text
    invoice_id = invoice.json()["id"]
    assert invoice.json()["total_amount"] == "1000.00"
    assert invoice.json()["amount_paid"] == "0.00"
    assert invoice.json()["remaining_amount"] == "1000.00"
    assert invoice.json()["payment_status"] == "unpaid"

    first_payment = pipeline_client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=auth,
        json={
            "payment_date": "2026-09-20",
            "amount": "400.00",
            "payment_method": "cash",
            "idempotency_key": "pipeline-payment-1",
        },
    )
    assert first_payment.status_code == 201, first_payment.text
    assert first_payment.json()["amount_paid"] == "400.00"
    assert first_payment.json()["remaining_amount"] == "600.00"
    assert first_payment.json()["payment_status"] == "partially_paid"

    second_payment = pipeline_client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=auth,
        json={
            "payment_date": "2026-09-21",
            "amount": "600.00",
            "payment_method": "bank_transfer",
            "idempotency_key": "pipeline-payment-2",
        },
    )
    assert second_payment.status_code == 201, second_payment.text
    assert second_payment.json()["amount_paid"] == "1000.00"
    assert second_payment.json()["remaining_amount"] == "0.00"
    assert second_payment.json()["payment_status"] == "paid"
    assert len(second_payment.json()["payments"]) == 2

    history = pipeline_client.get(f"/api/v1/invoices/{invoice_id}/payments", headers=auth)
    assert history.status_code == 200
    assert [payment["amount"] for payment in history.json()] == ["400.00", "600.00"]

    report = pipeline_client.get(
        "/api/v1/financial-reports/gross-profit?start_date=2026-09-20&end_date=2026-09-20&group_by=day",
        headers=auth,
    )
    assert report.status_code == 200, report.text
    report_body = report.json()
    assert report_body["sales_count"] == 1
    assert report_body["units_sold"] == 2
    assert report_body["sales_revenue"] == "1000.00"
    assert report_body["cogs"] == "600.00"
    assert report_body["gross_profit"] == "400.00"
    assert report_body["gross_margin_percent"] == "40.00"
    assert report_body["periods"] == [
        {
            "period": "2026-09-20",
            "sales_count": 1,
            "units_sold": 2,
            "sales_revenue": "1000.00",
            "cogs": "600.00",
            "gross_profit": "400.00",
            "gross_margin_percent": "40.00",
        }
    ]
