from datetime import UTC, datetime
from decimal import Decimal

from app.models.expense import ExpenseCategory
from app.models.payment import PaymentMethod
from fastapi.testclient import TestClient

from tests.test_sales import headers, setup_catalog


def test_create_and_list_expense(auth_client: TestClient):
    token, _, _, _ = setup_catalog(auth_client)
    auth = headers(token)
    today_str = str(datetime.now(UTC).date())

    payload = {
        "expense_date": today_str,
        "category": ExpenseCategory.RENT.value,
        "title": "Shop Rent October",
        "amount": "45000.00",
        "payment_method": PaymentMethod.CASH.value,
        "reference": "CHQ-101",
        "notes": "Paid by cash to landlord",
    }
    response = auth_client.post("/api/v1/expenses", headers=auth, json=payload)
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["title"] == "Shop Rent October"
    assert data["amount"] == "45000.00"
    assert data["category"] == "rent"

    # List expenses
    list_res = auth_client.get("/api/v1/expenses", headers=auth)
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["total"] >= 1
    assert Decimal(list_data["total_amount"]) >= Decimal("45000.00")


def test_net_profit_calculation(auth_client: TestClient):
    token, _, _, _ = setup_catalog(auth_client)
    auth = headers(token)

    response = auth_client.get("/api/v1/expenses/net-profit-report", headers=auth)
    assert response.status_code == 200
    data = response.json()
    assert "sales_revenue" in data
    assert "cogs" in data
    assert "gross_profit" in data
    assert "total_expenses" in data
    assert "net_profit" in data
    assert "expense_breakdown" in data
