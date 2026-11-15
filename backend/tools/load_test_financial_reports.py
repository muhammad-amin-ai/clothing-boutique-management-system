"""Deterministic high-volume benchmark for Phase 11/12 financial summaries.

This is a query/service benchmark, not a live-MySQL benchmark. It uses a file-backed
SQLite database so the exact synthetic dataset and timings are reproducible in an
environment without MySQL. Production MySQL EXPLAIN results must still be collected
against a representative MySQL 8 database.
"""
from __future__ import annotations

import json
import secrets
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from app.db.base import Base
from app.models import (
    Category,
    Customer,
    Department,
    Product,
    ProductVariant,
    Sale,
    SaleItem,
    User,
)
from app.schemas.financial import GrossProfitGroupBy
from app.services.financial import gross_profit_report
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "load-test-financial-reports.sqlite3"
SALES = 100_000
ITEMS_PER_SALE = 3
THREADS = 8
START = datetime(2025, 1, 1, tzinfo=UTC)
END = date(2025, 12, 31)


def make_engine():
    engine = create_engine(
        f"sqlite:///{DB_PATH}",
        connect_args={"check_same_thread": False, "timeout": 60},
        poolclass=NullPool,
    )
    with engine.begin() as connection:
        connection.execute(text("PRAGMA journal_mode=WAL"))
        connection.execute(text("PRAGMA synchronous=NORMAL"))
    return engine


def seed(engine) -> None:
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with SessionLocal.begin() as db:
        db.add(User(id=1, email="load-owner@example.com", full_name="Load Owner", password_hash=secrets.token_urlsafe(32), owner_setup_slot=1))
        db.add(Customer(id=1, name="Load Customer", is_walk_in=False, is_active=True, created_by_id=1))
        db.add(Department(id=1, code="women", name="Women's", is_active=True))
        db.add(Category(id=1, department_id=1, name="Load Category", is_active=True))
        db.add(Product(id=1, category_id=1, name="Load Product", is_active=True))
        for variant_id in range(1, ITEMS_PER_SALE + 1):
            db.add(ProductVariant(
                id=variant_id,
                product_id=1,
                size=f"S{variant_id}",
                color="Load Color",
                sku=f"LOAD-{variant_id}",
                purchase_price=Decimal("300.00"),
                selling_price=Decimal("500.00"),
                average_cost=Decimal("300.00"),
                low_stock_threshold=0,
                is_active=True,
            ))

    with SessionLocal.begin() as db:
        sales_batch = []
        for sale_id in range(1, SALES + 1):
            sale_date = START + timedelta(days=(sale_id - 1) % 365)
            sales_batch.append({
                "id": sale_id,
                "customer_id": 1,
                "sale_number": f"LOAD-{sale_id:07d}",
                "sale_date": sale_date,
                "status": "posted",
                "subtotal": Decimal("1530.00"),
                "discount_total": Decimal("0.00"),
                "total_amount": Decimal("1530.00"),
                "notes": None,
                "created_by_id": 1,
                "posted_by_id": 1,
                "posted_at": sale_date,
                "created_at": sale_date,
                "updated_at": sale_date,
            })
            if len(sales_batch) == 2_000:
                db.bulk_insert_mappings(Sale, sales_batch)
                sales_batch.clear()
        if sales_batch:
            db.bulk_insert_mappings(Sale, sales_batch)

        items_batch = []
        item_id = 1
        for sale_id in range(1, SALES + 1):
            for variant_id, price, cost in (
                (1, Decimal("500.00"), Decimal("300.00")),
                (2, Decimal("510.00"), Decimal("305.00")),
                (3, Decimal("520.00"), Decimal("310.00")),
            ):
                items_batch.append({
                    "id": item_id,
                    "sale_id": sale_id,
                    "variant_id": variant_id,
                    "quantity": 1,
                    "unit_price": price,
                    "discount_amount": Decimal("0.00"),
                    "line_subtotal": price,
                    "line_total": price,
                    "cost_snapshot": cost,
                })
                item_id += 1
            if len(items_batch) >= 6_000:
                db.bulk_insert_mappings(SaleItem, items_batch)
                items_batch.clear()
        if items_batch:
            db.bulk_insert_mappings(SaleItem, items_batch)


def run_once(SessionLocal, group_by: GrossProfitGroupBy) -> tuple[float, dict[str, object]]:
    started = time.perf_counter()
    with SessionLocal() as db:
        report = gross_profit_report(db, START.date(), END, group_by)
    elapsed = time.perf_counter() - started
    return elapsed, {
        "sales_count": report.sales_count,
        "units_sold": report.units_sold,
        "sales_revenue": str(report.sales_revenue),
        "cogs": str(report.cogs),
        "gross_profit": str(report.gross_profit),
        "periods": len(report.periods),
    }


def explain(engine) -> dict[str, str]:
    statements = {
        "revenue": "EXPLAIN QUERY PLAN SELECT date(sale_date), count(id), sum(total_amount) FROM sales WHERE status = 'posted' AND sale_date >= '2025-01-01' AND sale_date < '2026-01-01' GROUP BY date(sale_date)",
        "cogs": "EXPLAIN QUERY PLAN SELECT date(s.sale_date), sum(si.quantity), sum(si.quantity * si.cost_snapshot) FROM sale_items si JOIN sales s ON s.id = si.sale_id WHERE s.status = 'posted' AND s.sale_date >= '2025-01-01' AND s.sale_date < '2026-01-01' GROUP BY date(s.sale_date)",
    }
    with engine.connect() as connection:
        return {name: " | ".join(str(row[3]) for row in connection.execute(text(sql))) for name, sql in statements.items()}


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    for suffix in ("-wal", "-shm"):
        sidecar = Path(f"{DB_PATH}{suffix}")
        if sidecar.exists():
            sidecar.unlink()

    engine = make_engine()
    started = time.perf_counter()
    seed(engine)
    seed_seconds = time.perf_counter() - started
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    warmup_seconds, expected = run_once(SessionLocal, GrossProfitGroupBy.MONTH)
    with ThreadPoolExecutor(max_workers=THREADS) as pool:
        parallel_started = time.perf_counter()
        futures = [pool.submit(run_once, SessionLocal, GrossProfitGroupBy.MONTH) for _ in range(THREADS)]
        parallel_results = [future.result() for future in futures]
        wall_seconds = time.perf_counter() - parallel_started

    day_seconds, daily = run_once(SessionLocal, GrossProfitGroupBy.DAY)
    output = {
        "dataset": {"sales": SALES, "sale_items": SALES * ITEMS_PER_SALE, "date_span_days": 365, "threads": THREADS},
        "expected_totals": expected,
        "seed_seconds": round(seed_seconds, 3),
        "warmup_month_seconds": round(warmup_seconds, 3),
        "parallel_month": {
            "wall_seconds": round(wall_seconds, 3),
            "query_seconds": [round(result[0], 3) for result in parallel_results],
            "p50_seconds": round(statistics.median(result[0] for result in parallel_results), 3),
            "max_seconds": round(max(result[0] for result in parallel_results), 3),
            "reports_match": all(result[1] == expected for result in parallel_results),
        },
        "daily_query_seconds": round(day_seconds, 3),
        "daily_result": daily,
        "query_plan": explain(engine),
        "backend": "SQLite file benchmark; not a live MySQL result",
    }
    print(json.dumps(output, indent=2, default=str))
    engine.dispose()


if __name__ == "__main__":
    main()
