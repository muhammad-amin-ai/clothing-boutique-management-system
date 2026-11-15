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
def financial_client() -> Iterator[TestClient]:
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


def post_sale(
    client: TestClient,
    token: str,
    customer_id: int,
    sale_number: str,
    sale_date: str,
    unit_price: str,
    quantity: int = 1,
):
    response = client.post(
        "/api/v1/sales",
        headers=headers(token),
        json={
            "customer_id": customer_id,
            "sale_number": sale_number,
            "sale_date": sale_date,
            "items": [{"variant_id": 1, "quantity": quantity, "unit_price": unit_price, "discount_amount": "0.00"}],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_gross_profit_uses_sale_wac_snapshots_and_date_grouping(financial_client: TestClient):
    token, variant_id, _, customer_id = setup_catalog(financial_client)
    receive_stock(financial_client, token, variant_id, quantity=5, unit_cost="100.00")
    first_sale = post_sale(financial_client, token, customer_id, "SAL-GP-001", "2026-09-20", "250.00", quantity=2)
    assert first_sale["items"][0]["cost_snapshot"] == "100.00"

    receive_stock(financial_client, token, variant_id, quantity=4, unit_cost="200.00")
    second_sale = post_sale(financial_client, token, customer_id, "SAL-GP-002", "2026-10-01", "300.00")
    assert second_sale["items"][0]["cost_snapshot"] == "157.14"

    report = financial_client.get(
        "/api/v1/financial-reports/gross-profit?start_date=2026-09-01&end_date=2026-10-31&group_by=day",
        headers=headers(token),
    )
    assert report.status_code == 200
    body = report.json()
    assert body["sales_count"] == 2
    assert body["units_sold"] == 3
    assert body["sales_revenue"] == "800.00"
    assert body["cogs"] == "357.14"
    assert body["gross_profit"] == "442.86"
    assert body["gross_margin_percent"] == "55.36"
    assert [(period["period"], period["gross_profit"]) for period in body["periods"]] == [
        ("2026-09-20", "300.00"),
        ("2026-10-01", "142.86"),
    ]

    monthly = financial_client.get(
        "/api/v1/financial-reports/gross-profit?start_date=2026-09-01&end_date=2026-10-31&group_by=month",
        headers=headers(token),
    )
    assert monthly.status_code == 200
    assert [period["period"] for period in monthly.json()["periods"]] == ["2026-09", "2026-10"]

    september = financial_client.get(
        "/api/v1/financial-reports/gross-profit?start_date=2026-09-20&end_date=2026-09-20",
        headers=headers(token),
    )
    assert september.status_code == 200
    assert september.json()["sales_count"] == 1
    assert september.json()["sales_revenue"] == "500.00"
    assert september.json()["cogs"] == "200.00"
    assert september.json()["gross_profit"] == "300.00"


def test_gross_profit_rejects_invalid_date_range_and_requires_authentication(financial_client: TestClient):
    invalid = financial_client.get("/api/v1/financial-reports/gross-profit?start_date=2026-10-02&end_date=2026-10-01")
    assert invalid.status_code == 401

    token, _, _, _ = setup_catalog(financial_client)
    response = financial_client.get(
        "/api/v1/financial-reports/gross-profit?start_date=2026-10-02&end_date=2026-10-01",
        headers=headers(token),
    )
    assert response.status_code == 422
    assert "on or before" in response.json()["error"]["message"]


def test_gross_profit_has_zero_safe_empty_report(financial_client: TestClient):
    token, _, _, _ = setup_catalog(financial_client)
    response = financial_client.get(
        "/api/v1/financial-reports/gross-profit?start_date=2030-01-01&end_date=2030-01-31",
        headers=headers(token),
    )
    assert response.status_code == 200
    assert response.json()["sales_count"] == 0
    assert response.json()["sales_revenue"] == "0.00"
    assert response.json()["cogs"] == "0.00"
    assert response.json()["gross_profit"] == "0.00"
    assert response.json()["gross_margin_percent"] == "0.00"
    assert response.json()["periods"] == []


def test_gross_profit_does_not_multiply_revenue_for_multi_line_sales(financial_client: TestClient):
    token, variant_id, product_id, customer_id = setup_catalog(financial_client)
    second_variant = financial_client.post(
        f"/api/v1/products/{product_id}/variants",
        headers=headers(token),
        json={
            "size": "L",
            "color": "Black",
            "sku": "DRESS-BLACK-L-FIN",
            "purchase_price": "100.00",
            "selling_price": "500.00",
        },
    )
    assert second_variant.status_code == 201
    second_variant_id = second_variant.json()["id"]
    receive_stock(financial_client, token, variant_id, quantity=2, unit_cost="300.00")
    receive_stock(financial_client, token, second_variant_id, quantity=2, unit_cost="300.00")
    sale = financial_client.post(
        "/api/v1/sales",
        headers=headers(token),
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-MULTI-LINE-FIN",
            "sale_date": "2026-09-20",
            "items": [
                {"variant_id": variant_id, "quantity": 1, "unit_price": "500.00", "discount_amount": "0.00"},
                {"variant_id": second_variant_id, "quantity": 1, "unit_price": "500.00", "discount_amount": "0.00"},
            ],
        },
    )
    assert sale.status_code == 201, sale.text
    report = financial_client.get(
        "/api/v1/financial-reports/gross-profit?start_date=2026-09-20&end_date=2026-09-20", headers=headers(token)
    )
    assert report.status_code == 200
    assert report.json()["sales_revenue"] == "1000.00"
    assert report.json()["cogs"] == "600.00"
    assert report.json()["gross_profit"] == "400.00"
