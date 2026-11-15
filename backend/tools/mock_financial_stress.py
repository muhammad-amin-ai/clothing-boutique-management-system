"""Mock concurrent financial stress test.

Uses a file-backed SQLite database because this environment has no MySQL server.
It exercises the real FastAPI endpoints with independent sessions and threads.
"""

import json
import os
import threading
import time
from collections import Counter
from pathlib import Path

os.environ["APP_ENV"] = "testing"
os.environ["DB_PASSWORD"] = "stress-test-placeholder"
os.environ["JWT_SECRET"] = "stress-test-jwt-secret-that-is-long-enough"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.invoice import Invoice
from app.models.payment import Payment
from tests.test_sales import headers, receive_stock, setup_catalog

DB_PATH = Path("/tmp/boutique-financial-stress.sqlite3")
MANAGER_COUNT = 5
INVOICE_COUNT = 5
PAYMENTS_PER_INVOICE = 5
PAYMENT_AMOUNT = "200.00"
REPORT_WORKERS = 10


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    engine = create_engine(
        f"sqlite:///{DB_PATH}",
        connect_args={"check_same_thread": False, "timeout": 30},
        pool_size=40,
        max_overflow=20,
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
    results: list[dict] = []
    results_lock = threading.Lock()
    try:
        with TestClient(app) as setup_client:
            owner_token, variant_id, _, customer_id = setup_catalog(setup_client)
            owner_headers = headers(owner_token)
            manager_tokens = []
            for index in range(MANAGER_COUNT):
                email = f"stress-manager-{index}@example.com"
                created = setup_client.post(
                    "/api/v1/users",
                    headers=owner_headers,
                    json={"email": email, "full_name": f"Stress Manager {index}", "password": "manager-password-123", "role": "manager"},
                )
                assert created.status_code == 201, created.text
                logged_in = setup_client.post("/api/v1/auth/login", json={"email": email, "password": "manager-password-123"})
                assert logged_in.status_code == 200, logged_in.text
                manager_tokens.append(logged_in.json()["access_token"])

            receive_stock(setup_client, owner_token, variant_id, quantity=INVOICE_COUNT * 2, unit_cost="300.00")
            invoice_ids = []
            for invoice_index in range(INVOICE_COUNT):
                sale = setup_client.post(
                    "/api/v1/sales",
                    headers=owner_headers,
                    json={
                        "customer_id": customer_id,
                        "sale_number": f"SAL-STRESS-{invoice_index}",
                        "sale_date": "2026-09-20",
                        "items": [{"variant_id": variant_id, "quantity": 2, "unit_price": "500.00", "discount_amount": "0.00"}],
                    },
                )
                assert sale.status_code == 201, sale.text
                invoice = setup_client.post(
                    "/api/v1/invoices",
                    headers=owner_headers,
                    json={"sale_id": sale.json()["id"], "invoice_number": f"INV-STRESS-{invoice_index}", "invoice_date": "2026-09-20"},
                )
                assert invoice.status_code == 201, invoice.text
                invoice_ids.append(invoice.json()["id"])

        total_workers = INVOICE_COUNT * PAYMENTS_PER_INVOICE + REPORT_WORKERS
        barrier = threading.Barrier(total_workers)

        def record(result: dict) -> None:
            with results_lock:
                results.append(result)

        def payment_worker(worker_index: int, invoice_id: int, payment_index: int) -> None:
            token = manager_tokens[worker_index % len(manager_tokens)]
            try:
                with TestClient(app) as client:
                    barrier.wait(timeout=30)
                    started = time.perf_counter()
                    response = client.post(
                        f"/api/v1/invoices/{invoice_id}/payments",
                        headers=headers(token),
                        json={
                            "payment_date": "2026-09-20",
                            "amount": PAYMENT_AMOUNT,
                            "payment_method": "cash" if payment_index % 2 == 0 else "bank_transfer",
                            "idempotency_key": f"stress-{invoice_id}-{payment_index}",
                            "reference": f"STRESS-{invoice_id}-{payment_index}",
                        },
                    )
                    record({"kind": "payment", "status": response.status_code, "elapsed_ms": round((time.perf_counter() - started) * 1000, 2), "body": response.json()})
            except Exception as exc:
                record({"kind": "payment", "status": "exception", "error": f"{type(exc).__name__}: {exc}"})

        def report_worker(worker_index: int) -> None:
            token = manager_tokens[worker_index % len(manager_tokens)]
            try:
                with TestClient(app) as client:
                    barrier.wait(timeout=30)
                    started = time.perf_counter()
                    response = client.get(
                        "/api/v1/financial-reports/gross-profit?start_date=2026-09-20&end_date=2026-09-20&group_by=day",
                        headers=headers(token),
                    )
                    body = response.json()
                    record({"kind": "report", "status": response.status_code, "elapsed_ms": round((time.perf_counter() - started) * 1000, 2), "gross_profit": body.get("gross_profit"), "cogs": body.get("cogs"), "error": body.get("error")})
            except Exception as exc:
                record({"kind": "report", "status": "exception", "error": f"{type(exc).__name__}: {exc}"})

        threads = []
        for invoice_id in invoice_ids:
            for payment_index in range(PAYMENTS_PER_INVOICE):
                threads.append(threading.Thread(target=payment_worker, args=(len(threads), invoice_id, payment_index), daemon=True))
        for report_index in range(REPORT_WORKERS):
            threads.append(threading.Thread(target=report_worker, args=(report_index,), daemon=True))

        started = time.perf_counter()
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=60)
        wall_ms = round((time.perf_counter() - started) * 1000, 2)

        with session_factory() as db:
            payment_rows = int(db.scalar(select(func.count(Payment.id))) or 0)
            payment_total = db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)))
            invoice_states = list(db.scalars(select(Invoice).order_by(Invoice.id)).all())
            persisted = [{"invoice_id": invoice.id, "amount_paid": str(invoice.amount_paid), "payment_status": invoice.payment_status.value} for invoice in invoice_states]

        with TestClient(app) as final_client:
            final_report_response = final_client.get(
                "/api/v1/financial-reports/gross-profit?start_date=2026-09-20&end_date=2026-09-20&group_by=day",
                headers=headers(manager_tokens[0]),
            )
            final_report = final_report_response.json()

        completed = len(results)
        status_counts = Counter(str(item.get("status")) for item in results)
        payment_status_counts = Counter(str(item.get("status")) for item in results if item.get("kind") == "payment")
        report_status_counts = Counter(str(item.get("status")) for item in results if item.get("kind") == "report")
        print(json.dumps({
            "workers": total_workers,
            "completed_workers": completed,
            "wall_time_ms": wall_ms,
            "status_counts": dict(status_counts),
            "payment_status_counts": dict(payment_status_counts),
            "report_status_counts": dict(report_status_counts),
            "payment_rows": payment_rows,
            "payment_total": str(payment_total),
            "expected_payment_rows": INVOICE_COUNT * PAYMENTS_PER_INVOICE,
            "expected_payment_total": str(INVOICE_COUNT * PAYMENTS_PER_INVOICE * 200),
            "invoices": persisted,
            "final_report_status": final_report_response.status_code,
            "final_report": {key: final_report.get(key) for key in ("sales_count", "sales_revenue", "cogs", "gross_profit", "gross_margin_percent")},
            "invoice_aggregate_drift": any(invoice["amount_paid"] != "1000.00" for invoice in persisted),
            "errors": [item for item in results if item.get("status") not in (200, 201)],
        }, indent=2, default=str))
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(engine)
        engine.dispose()
        if DB_PATH.exists():
            DB_PATH.unlink()


if __name__ == "__main__":
    main()
