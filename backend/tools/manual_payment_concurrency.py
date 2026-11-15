import json
import os
import threading
from pathlib import Path

os.environ["APP_ENV"] = "testing"
os.environ["DB_PASSWORD"] = "unit-test-placeholder"
os.environ["JWT_SECRET"] = "unit-test-jwt-secret-that-is-long-enough"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.api.v1.endpoints.invoices import router as invoices_router
from app.db.session import get_db
from app.main import app
from app.models.invoice import Invoice
from app.models.payment import Payment
from tests.test_invoices import auth, setup_sale

DB_PATH = Path("/tmp/payment-concurrency.sqlite3")
if DB_PATH.exists():
    DB_PATH.unlink()
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False, "timeout": 10})
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def override_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
results = []
barrier = threading.Barrier(2)

try:
    with TestClient(app) as setup_client:
        token, sale_id, _ = setup_sale(setup_client)
        invoice_response = setup_client.post(
            "/api/v1/invoices",
            headers=auth(token),
            json={"sale_id": sale_id, "invoice_number": "INV-CONCURRENCY-001", "invoice_date": "2026-09-20"},
        )
        assert invoice_response.status_code == 201, invoice_response.text
        invoice_id = invoice_response.json()["id"]

    def submit(index: int) -> None:
        with TestClient(app) as client:
            barrier.wait(timeout=10)
            response = client.post(
                f"/api/v1/invoices/{invoice_id}/payments",
                headers=auth(token),
                json={
                    "payment_date": "2026-09-20",
                    "amount": "100.00",
                    "payment_method": "cash",
                    "idempotency_key": "manual-concurrent-duplicate-key",
                    "reference": "CONCURRENT-TEST",
                },
            )
            results.append({"thread": index, "status": response.status_code, "body": response.json()})

    threads = [threading.Thread(target=submit, args=(index,)) for index in (1, 2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)

    with SessionLocal() as db:
        payment_count = db.scalar(select(func.count(Payment.id)).where(Payment.invoice_id == invoice_id))
        amount_paid = db.scalar(select(Invoice.amount_paid).where(Invoice.id == invoice_id))

    print(json.dumps({"results": sorted(results, key=lambda item: item["thread"]), "payment_count": payment_count, "amount_paid": str(amount_paid)}, default=str, indent=2))
finally:
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
    if DB_PATH.exists():
        DB_PATH.unlink()
