from fastapi.testclient import TestClient

from tests.test_sales import headers, receive_stock, setup_catalog


def test_pos_checkout_flow(auth_client: TestClient):
    token, variant_id, _, customer_id = setup_catalog(auth_client)
    receive_stock(auth_client, token, variant_id, quantity=10, unit_cost="80.00")
    auth = headers(token)

    pos_payload = {
        "customer_id": customer_id,
        "payment_method": "cash",
        "cash_tendered": "500.00",
        "notes": "Fast POS Cash Sale",
        "items": [
            {
                "variant_id": variant_id,
                "quantity": 2,
                "unit_price": "200.00",
                "discount_amount": "20.00",
            }
        ],
    }

    response = auth_client.post("/api/v1/pos/checkout", headers=auth, json=pos_payload)
    assert response.status_code == 201, response.text
    data = response.json()

    # Verify Sale was created
    assert "sale" in data
    assert data["sale"]["total_amount"] == "380.00"

    # Verify Invoice was created
    assert "invoice" in data
    assert data["invoice"]["status"] == "issued"

    # Verify Thermal Receipt Data is generated
    assert "receipt" in data
    receipt = data["receipt"]
    assert receipt["total_amount"] == "380.00"
    assert receipt["amount_paid"] == "380.00"
    assert receipt["change_due"] == "120.00"  # 500 tendered - 380 total = 120 change!
    assert len(receipt["items"]) == 1
    assert receipt["items"][0]["quantity"] == 2
