from collections.abc import Iterator
from decimal import Decimal

import pytest
from app.services import payments as payment_service
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.test_invoices import auth, invoice_client, setup_sale


@pytest.fixture
def client() -> Iterator[TestClient]:
    yield from invoice_client()


def create_invoice(client: TestClient) -> tuple[str, int]:
    token, sale_id, _ = setup_sale(client)
    response = client.post(
        "/api/v1/invoices",
        headers=auth(token),
        json={"sale_id": sale_id, "invoice_number": "INV-PAY-001", "invoice_date": "2026-09-20"},
    )
    assert response.status_code == 201
    return token, response.json()["id"]


def test_payment_updates_amounts_and_status_and_preserves_history(client: TestClient):
    token, invoice_id = create_invoice(client)
    headers = auth(token)

    first = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={
            "payment_date": "2026-09-20",
            "amount": "200.00",
            "payment_method": "cash",
            "idempotency_key": "payment-first-key",
            "reference": "RCPT-1",
        },
    )
    assert first.status_code == 201
    assert first.json()["payment_status"] == "partially_paid"
    assert first.json()["amount_paid"] == "200.00"
    assert first.json()["remaining_amount"] == "190.00"
    assert len(first.json()["payments"]) == 1
    assert first.json()["payments"][0]["payment_method"] == "cash"

    second = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={
            "payment_date": "2026-09-21",
            "amount": "190.00",
            "payment_method": "bank_transfer",
            "idempotency_key": "payment-second-key",
            "reference": "TX-2",
        },
    )
    assert second.status_code == 201
    assert second.json()["payment_status"] == "paid"
    assert second.json()["amount_paid"] == "390.00"
    assert second.json()["remaining_amount"] == "0.00"
    assert len(second.json()["payments"]) == 2

    history = client.get(f"/api/v1/invoices/{invoice_id}/payments", headers=headers)
    assert history.status_code == 200
    assert [payment["amount"] for payment in history.json()] == ["200.00", "190.00"]


def test_payment_rejects_overpayment_without_partial_record(client: TestClient):
    token, invoice_id = create_invoice(client)
    headers = auth(token)
    response = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={
            "payment_date": "2026-09-20",
            "amount": "390.01",
            "payment_method": "card",
            "idempotency_key": "payment-over-key",
        },
    )
    assert response.status_code == 422
    invoice = client.get(f"/api/v1/invoices/{invoice_id}", headers=headers)
    assert invoice.json()["amount_paid"] == "0.00"
    assert invoice.json()["remaining_amount"] == "390.00"
    assert invoice.json()["payment_status"] == "unpaid"
    assert invoice.json()["payments"] == []


def test_payment_rejects_zero_invalid_method_and_payment_after_full_payment(client: TestClient):
    token, invoice_id = create_invoice(client)
    headers = auth(token)
    zero = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={
            "payment_date": "2026-09-20",
            "amount": "0.00",
            "payment_method": "other",
            "idempotency_key": "payment-zero-key",
        },
    )
    assert zero.status_code == 422
    invalid_method = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={
            "payment_date": "2026-09-20",
            "amount": "1.00",
            "payment_method": "cheque",
            "idempotency_key": "payment-invalid-key",
        },
    )
    assert invalid_method.status_code == 422

    paid = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={
            "payment_date": "2026-09-20",
            "amount": "390.00",
            "payment_method": "other",
            "idempotency_key": "payment-full-key",
        },
    )
    assert paid.status_code == 201
    duplicate = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={
            "payment_date": "2026-09-21",
            "amount": "1.00",
            "payment_method": "cash",
            "idempotency_key": "payment-after-full-key",
        },
    )
    assert duplicate.status_code == 422
    assert len(client.get(f"/api/v1/invoices/{invoice_id}/payments", headers=headers).json()) == 1


def test_staff_can_read_but_cannot_post_payments(client: TestClient):
    token, invoice_id = create_invoice(client)
    owner_headers = auth(token)
    staff = client.post(
        "/api/v1/users",
        headers=owner_headers,
        json={
            "email": "payment-staff@example.com",
            "full_name": "Payment Staff",
            "password": "staff-password-123",
            "role": "staff",
        },
    )
    assert staff.status_code == 201
    staff_token = client.post(
        "/api/v1/auth/login", json={"email": "payment-staff@example.com", "password": "staff-password-123"}
    ).json()["access_token"]
    staff_headers = auth(staff_token)
    assert client.get(f"/api/v1/invoices/{invoice_id}/payments", headers=staff_headers).status_code == 200
    denied = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=staff_headers,
        json={
            "payment_date": "2026-09-20",
            "amount": "1.00",
            "payment_method": "cash",
            "idempotency_key": "payment-staff-key",
        },
    )
    assert denied.status_code == 403


def test_payment_commit_failure_rolls_back_invoice_and_payment(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    token, invoice_id = create_invoice(client)
    headers = auth(token)
    original_commit = Session.commit
    state = {"failed": False}

    def fail_once(session: Session):
        if not state["failed"]:
            state["failed"] = True
            raise RuntimeError("simulated payment commit failure")
        return original_commit(session)

    monkeypatch.setattr(Session, "commit", fail_once)
    failed = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={
            "payment_date": "2026-09-20",
            "amount": "100.00",
            "payment_method": "cash",
            "idempotency_key": "payment-failure-key",
        },
    )
    assert failed.status_code == 500

    invoice = client.get(f"/api/v1/invoices/{invoice_id}", headers=headers)
    assert invoice.status_code == 200
    assert invoice.json()["amount_paid"] == "0.00"
    assert invoice.json()["remaining_amount"] == "390.00"
    assert invoice.json()["payment_status"] == "unpaid"
    assert invoice.json()["payments"] == []


def test_payment_retry_is_idempotent_and_conflicting_payload_is_rejected(client: TestClient):
    token, invoice_id = create_invoice(client)
    headers = auth(token)
    payload = {
        "payment_date": "2026-09-20",
        "amount": "100.00",
        "payment_method": "cash",
        "idempotency_key": "retry-safe-key",
    }
    first = client.post(f"/api/v1/invoices/{invoice_id}/payments", headers=headers, json=payload)
    retry = client.post(f"/api/v1/invoices/{invoice_id}/payments", headers=headers, json=payload)
    assert first.status_code == 201
    assert retry.status_code == 201
    assert retry.json()["amount_paid"] == "100.00"
    assert len(retry.json()["payments"]) == 1

    conflict = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={**payload, "amount": "101.00"},
    )
    assert conflict.status_code == 409
    assert client.get(f"/api/v1/invoices/{invoice_id}", headers=headers).json()["amount_paid"] == "100.00"


def test_payment_can_be_reversed_once_and_reversal_retry_is_idempotent(client: TestClient):
    token, invoice_id = create_invoice(client)
    headers = auth(token)
    posted = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={
            "payment_date": "2026-09-20",
            "amount": "100.00",
            "payment_method": "card",
            "idempotency_key": "reversible-payment-key",
        },
    )
    assert posted.status_code == 201
    payment_id = posted.json()["payments"][0]["id"]
    reversal = {"reversal_date": "2026-09-21", "idempotency_key": "reversal-key", "reason": "Customer payment returned"}

    first = client.post(f"/api/v1/invoices/{invoice_id}/payments/{payment_id}/reverse", headers=headers, json=reversal)
    retry = client.post(f"/api/v1/invoices/{invoice_id}/payments/{payment_id}/reverse", headers=headers, json=reversal)
    assert first.status_code == 201
    assert retry.status_code == 201
    assert retry.json()["amount_paid"] == "0.00"
    assert retry.json()["payment_status"] == "unpaid"
    assert len(retry.json()["payments"]) == 2
    assert retry.json()["payments"][1]["is_reversal"] is True
    assert retry.json()["payments"][1]["amount"] == "-100.00"

    different = client.post(
        f"/api/v1/invoices/{invoice_id}/payments/{payment_id}/reverse",
        headers=headers,
        json={**reversal, "idempotency_key": "second-reversal-key"},
    )
    assert different.status_code == 422


def test_inconsistent_payment_ledger_blocks_new_payment(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    token, invoice_id = create_invoice(client)
    headers = auth(token)
    monkeypatch.setattr(payment_service, "_ledger_total", lambda db, current_invoice_id: Decimal("1.00"))
    response = client.post(
        f"/api/v1/invoices/{invoice_id}/payments",
        headers=headers,
        json={
            "payment_date": "2026-09-20",
            "amount": "100.00",
            "payment_method": "cash",
            "idempotency_key": "inconsistent-ledger-key",
        },
    )
    assert response.status_code == 409
    invoice = client.get(f"/api/v1/invoices/{invoice_id}", headers=headers).json()
    assert invoice["amount_paid"] == "0.00"
    assert invoice["payments"] == []
