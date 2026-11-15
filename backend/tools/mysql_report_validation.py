"""Live MySQL 8 validation for revenue and WAC-based COGS reports."""
from __future__ import annotations

import json
import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

from app.schemas.financial import GrossProfitGroupBy
from app.services.financial import gross_profit_report
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

SALES = 100_000
THREADS = 8
START = datetime(2025, 1, 1, tzinfo=UTC)
DB_NAME = os.environ.get("DB_NAME", "boutique_db")
PASSWORD = os.environ["DB_PASSWORD"]
USER = os.environ.get("DB_USER", "boutique_user")
HOST = os.environ.get("DB_HOST", "127.0.0.1")
PORT = int(os.environ.get("DB_PORT", "3306"))
URL = f"mysql+pymysql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}?charset=utf8mb4"


def engine():
    return create_engine(URL, pool_pre_ping=True, pool_size=THREADS, max_overflow=THREADS, pool_recycle=1800)


def seed(db_engine) -> None:
    with db_engine.begin() as db:
        db.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for table in ("sale_items", "sales", "product_variants", "products", "categories", "departments", "customers", "users"):
            db.execute(text(f"TRUNCATE TABLE {table}"))
        db.execute(text("SET FOREIGN_KEY_CHECKS=1"))
        db.execute(text("""INSERT INTO users
            (id,email,owner_setup_slot,full_name,password_hash,role,is_active,created_at,updated_at)
            VALUES (1,'mysql-load-owner@example.com',1,'MySQL Load Owner','unused','owner',1,NOW(),NOW())"""))
        db.execute(text("""INSERT INTO customers
            (id,name,phone,email,address,notes,is_walk_in,is_active,created_by_id,created_at,updated_at)
            VALUES (1,'MySQL Load Customer',NULL,NULL,NULL,NULL,0,1,1,NOW(),NOW())"""))
        db.execute(text("INSERT INTO departments (id,code,name,is_active,created_at,updated_at) VALUES (1,'women','Women',1,NOW(),NOW())"))
        db.execute(text("INSERT INTO categories (id,department_id,name,is_active,created_at,updated_at) VALUES (1,1,'Load Category',1,NOW(),NOW())"))
        db.execute(text("INSERT INTO products (id,category_id,name,description,is_active,created_at,updated_at) VALUES (1,1,'Load Product',NULL,1,NOW(),NOW())"))
        db.execute(text("""INSERT INTO product_variants
            (id,product_id,size,color,sku,barcode,purchase_price,selling_price,average_cost,low_stock_threshold,is_active,created_at,updated_at)
            VALUES (1,1,'S1','Load','MYSQL-LOAD-1',NULL,300.00,500.00,300.00,0,1,NOW(),NOW()),
                   (2,1,'S2','Load','MYSQL-LOAD-2',NULL,305.00,510.00,305.00,0,1,NOW(),NOW()),
                   (3,1,'S3','Load','MYSQL-LOAD-3',NULL,310.00,520.00,310.00,0,1,NOW(),NOW())"""))

    sales_sql = text("""INSERT INTO sales
        (id,customer_id,sale_number,sale_date,status,subtotal,discount_total,total_amount,notes,created_by_id,posted_by_id,posted_at,created_at,updated_at)
        VALUES (:id,1,:number,:sale_date,'posted',1530.00,0.00,1530.00,NULL,1,1,:sale_date,:sale_date,:sale_date)""")
    items_sql = text("""INSERT INTO sale_items
        (id,sale_id,variant_id,quantity,unit_price,discount_amount,line_subtotal,line_total,cost_snapshot)
        VALUES (:id,:sale_id,:variant_id,1,:price,0.00,:price,:price,:cost)""")
    Sales = []
    Items = []
    item_id = 1
    with db_engine.begin() as db:
        for sale_id in range(1, SALES + 1):
            sale_date = START + timedelta(days=(sale_id - 1) % 365)
            Sales.append({"id": sale_id, "number": f"MYSQL-LOAD-{sale_id:07d}", "sale_date": sale_date})
            for variant_id, price, cost in ((1, 500.00, 300.00), (2, 510.00, 305.00), (3, 520.00, 310.00)):
                Items.append({"id": item_id, "sale_id": sale_id, "variant_id": variant_id, "price": price, "cost": cost})
                item_id += 1
            if len(Sales) >= 2_000:
                db.execute(sales_sql, Sales)
                db.execute(items_sql, Items)
                Sales.clear()
                Items.clear()
        if Sales:
            db.execute(sales_sql, Sales)
            db.execute(items_sql, Items)


def query_once(SessionLocal):
    started = time.perf_counter()
    with SessionLocal() as db:
        report = gross_profit_report(db, START.date(), (START + timedelta(days=364)).date(), GrossProfitGroupBy.MONTH)
    return time.perf_counter() - started, {
        "sales_count": report.sales_count,
        "units_sold": report.units_sold,
        "sales_revenue": str(report.sales_revenue),
        "cogs": str(report.cogs),
        "gross_profit": str(report.gross_profit),
        "periods": len(report.periods),
    }


def explain(db_engine):
    statements = {
        "revenue": "EXPLAIN FORMAT=JSON SELECT DATE(sale_date), COUNT(id), COALESCE(SUM(total_amount),0) FROM sales WHERE status='posted' AND sale_date >= '2025-01-01' AND sale_date < '2026-01-01' GROUP BY DATE(sale_date)",
        "cogs": "EXPLAIN FORMAT=JSON SELECT DATE(s.sale_date), COALESCE(SUM(si.quantity),0), COALESCE(SUM(si.quantity * si.cost_snapshot),0) FROM sale_items si JOIN sales s ON s.id=si.sale_id WHERE s.status='posted' AND s.sale_date >= '2025-01-01' AND s.sale_date < '2026-01-01' GROUP BY DATE(s.sale_date)",
    }
    with db_engine.connect() as db:
        return {name: db.execute(text(sql)).scalar_one() for name, sql in statements.items()}


def main():
    db_engine = engine()
    started = time.perf_counter()
    seed(db_engine)
    seed_seconds = time.perf_counter() - started
    with db_engine.begin() as db:
        analyze = [str(row) for row in db.execute(text("ANALYZE TABLE sales, sale_items, product_variants"))]
    SessionLocal = sessionmaker(bind=db_engine, autoflush=False, expire_on_commit=False)
    warmup_seconds, expected = query_once(SessionLocal)
    with ThreadPoolExecutor(max_workers=THREADS) as pool:
        parallel_started = time.perf_counter()
        results = list(pool.map(lambda _: query_once(SessionLocal), range(THREADS)))
        wall_seconds = time.perf_counter() - parallel_started
    print(json.dumps({
        "mysql_version": db_engine.connect().execute(text("SELECT VERSION()")).scalar_one(),
        "dataset": {"sales": SALES, "sale_items": SALES * 3, "threads": THREADS},
        "seed_seconds": round(seed_seconds, 3),
        "analyze_table": analyze,
        "warmup_seconds": round(warmup_seconds, 3),
        "parallel_wall_seconds": round(wall_seconds, 3),
        "parallel_p50_seconds": round(statistics.median(item[0] for item in results), 3),
        "parallel_max_seconds": round(max(item[0] for item in results), 3),
        "reports_match": all(item[1] == expected for item in results),
        "expected_totals": expected,
        "explain_json": explain(db_engine),
    }, indent=2, default=str))
    db_engine.dispose()


if __name__ == "__main__":
    main()
