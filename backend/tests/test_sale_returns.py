from fastapi.testclient import TestClient

from tests.test_sales import headers, receive_stock, setup_catalog


def test_create_sale_return_and_restock(auth_client: TestClient):
    token, variant_id, _, customer_id = setup_catalog(auth_client)
    receive_stock(auth_client, token, variant_id, quantity=10, unit_cost="80.00")
    auth = headers(token)

    # 1. Post a sale for 3 units
    sale_res = auth_client.post(
        "/api/v1/sales",
        headers=auth,
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-RET-0001",
            "sale_date": "2026-10-17",
            "items": [{"variant_id": variant_id, "quantity": 3, "unit_price": "200.00"}],
        },
    )
    assert sale_res.status_code == 201
    sale_data = sale_res.json()
    sale_id = sale_data["id"]
    sale_item_id = sale_data["items"][0]["id"]

    # Check stock after sale: was 10, sold 3 -> should be 7
    inv_res = auth_client.get(f"/api/v1/inventory/{variant_id}", headers=auth)
    assert inv_res.json()["current_stock"] == 7

    # 2. Return 1 unit (e.g. Size exchange)
    return_res = auth_client.post(
        "/api/v1/returns",
        headers=auth,
        json={
            "sale_id": sale_id,
            "reason": "Size exchange: customer wants L instead of M",
            "refund_method": "cash",
            "items": [
                {
                    "sale_item_id": sale_item_id,
                    "variant_id": variant_id,
                    "quantity": 1,
                    "refund_amount": "200.00",
                    "restock": True,
                }
            ],
        },
    )
    assert return_res.status_code == 201, return_res.text
    ret_data = return_res.json()
    assert ret_data["total_refund_amount"] == "200.00"
    assert ret_data["return_number"].startswith("RET-")

    # 3. Check stock: 7 + 1 returned = 8!
    inv_res_after = auth_client.get(f"/api/v1/inventory/{variant_id}", headers=auth)
    assert inv_res_after.json()["current_stock"] == 8

    # 4. List returns
    list_res = auth_client.get(f"/api/v1/returns?sale_id={sale_id}", headers=auth)
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1


def test_cannot_return_more_than_sold_quantity(auth_client: TestClient):
    token, variant_id, _, customer_id = setup_catalog(auth_client)
    receive_stock(auth_client, token, variant_id, quantity=5, unit_cost="80.00")
    auth = headers(token)

    sale_res = auth_client.post(
        "/api/v1/sales",
        headers=auth,
        json={
            "customer_id": customer_id,
            "sale_number": "SAL-RET-0002",
            "sale_date": "2026-10-17",
            "items": [{"variant_id": variant_id, "quantity": 2, "unit_price": "200.00"}],
        },
    )
    sale_data = sale_res.json()
    sale_item_id = sale_data["items"][0]["id"]

    # Try to return 5 units when only 2 were sold
    bad_return = auth_client.post(
        "/api/v1/returns",
        headers=auth,
        json={
            "sale_id": sale_data["id"],
            "reason": "Test excessive return",
            "items": [
                {
                    "sale_item_id": sale_item_id,
                    "variant_id": variant_id,
                    "quantity": 5,
                    "refund_amount": "1000.00",
                }
            ],
        },
    )
    assert bad_return.status_code in (400, 422)
