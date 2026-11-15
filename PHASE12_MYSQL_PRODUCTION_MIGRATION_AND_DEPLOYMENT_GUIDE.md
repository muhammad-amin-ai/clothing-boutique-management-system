# Phase 12 Reports & Analytics — Production MySQL Migration and Deployment Guide

**Document status:** Ready for production runbook review  
**Migration head:** `0012`  
**Scope:** Reports and Analytics only  
**Database:** MySQL 8 with InnoDB  
**Financial rule:** COGS continues to use the permanent Weighted Average Cost (WAC) SaleItem snapshots.

## 1. Executive deployment decision

Phase 12 does not add reporting tables or duplicate business data. It adds authenticated report APIs and a frontend dashboard over the existing sales, purchases, inventory, stock-movement, customer, supplier, invoice, payment, and SaleItem records.

Migration `0012` adds three single-column indexes:

| Table | Index | Purpose |
| --- | --- | --- |
| `customers` | `ix_customers_created_at` on `created_at` | Date-filtered customer reports |
| `suppliers` | `ix_suppliers_created_at` on `created_at` | Date-filtered supplier reports |
| `stock_movements` | `ix_stock_movements_created_at` on `created_at` | Date-filtered stock-movement reports |

The migration is metadata-only. It does not alter existing rows or financial values. It can be rolled back to revision `0011` by dropping those three indexes, although rolling back the application code at the same time is required to keep the deployed code and schema aligned.

The migration should be applied through Alembic. **Do not create these indexes manually and do not mark the migration as applied without running it.**

## 2. Pre-deployment checklist

### Source and release checks

- [ ] Confirm the release contains `backend/alembic/versions/20260920_0012_reports_indexes.py`.
- [ ] Confirm the release contains `backend/app/services/reports.py`, `backend/app/schemas/reports.py`, and `backend/app/api/v1/endpoints/reports.py`.
- [ ] Confirm the frontend contains `frontend/src/pages/ReportsPage.tsx` and `frontend/src/api/reports.ts`.
- [ ] Confirm the intended application revision is recorded in the release system.
- [ ] Confirm no unreviewed Alembic migration exists after `0012`.
- [ ] Confirm the application and the migration use the same production `.env` values.

### Database safety checks

- [ ] Confirm a recent tested backup exists for the application database.
- [ ] Confirm the backup restore procedure has been verified or that the latest restore test is within the organization’s recovery objective.
- [ ] Confirm the database has sufficient free disk space for three secondary indexes and temporary index-build work.
- [ ] Confirm the MySQL account used by Alembic has the required `ALTER` and index privileges.
- [ ] Confirm `DB_NAME` and `TEST_DB_NAME` are different. Never run the integration suite against the application database.
- [ ] Confirm the target is MySQL 8 and uses InnoDB for the application tables.
- [ ] Confirm no long-running transaction is holding metadata locks on `customers`, `suppliers`, or `stock_movements`.
- [ ] Select a maintenance period. MySQL 8 InnoDB commonly supports online index creation, but the actual lock behavior depends on table state, server settings, workload, and the exact DDL plan.

### Application safety checks

- [ ] Confirm `APP_ENV=production` and `DEBUG=false`.
- [ ] Confirm `JWT_SECRET` and `DB_PASSWORD` are supplied through the secret manager or protected environment configuration.
- [ ] Confirm `CORS_ORIGINS` contains only the production frontend origins.
- [ ] Confirm the application connection pool is sized for the production workload.
- [ ] Confirm a deployment rollback package is available for the previous application version.

## 3. Staging validation

Apply the release to a staging MySQL 8 database that contains a representative copy of production data. Use a separate staging database and credentials.

From the backend directory, run:

```powershell
alembic current
alembic upgrade head
alembic current
pytest -m mysql -ra -q
```

The expected Alembic head is:

```text
0012 (head)
```

Validate that the migration created the indexes:

```sql
SHOW INDEX FROM customers WHERE Key_name = 'ix_customers_created_at';
SHOW INDEX FROM suppliers WHERE Key_name = 'ix_suppliers_created_at';
SHOW INDEX FROM stock_movements WHERE Key_name = 'ix_stock_movements_created_at';
```

Run the full report smoke test with an authenticated user. Verify the following endpoints for a known staging date range:

```text
GET /api/v1/reports/overview?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD
GET /api/v1/reports/sales?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&limit=25&offset=0
GET /api/v1/reports/purchases?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&limit=25&offset=0
GET /api/v1/reports/inventory?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&limit=25&offset=0
GET /api/v1/reports/stock-movements?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&limit=25&offset=0
GET /api/v1/reports/women-inventory?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&limit=25&offset=0
GET /api/v1/reports/men-inventory?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&limit=25&offset=0
GET /api/v1/reports/customers?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&limit=25&offset=0
GET /api/v1/reports/suppliers?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&limit=25&offset=0
GET /api/v1/reports/invoices?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&limit=25&offset=0
GET /api/v1/reports/payments?preset=custom&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&limit=25&offset=0
```

For a controlled financial fixture, verify that revenue, COGS, and gross profit match the existing SaleItem WAC snapshots. Payment settlement must not change COGS or gross profit.

## 4. Production migration procedure

### Step 1 — Announce and prepare

Record the deployment start time, target application version, target database host, target database name, and the operator. Confirm that the backup and rollback package are available. If the database is busy, drain or pause nonessential write traffic during the index DDL.

### Step 2 — Verify current state

Run the following with the production environment loaded. Do not place passwords directly in shell history.

```powershell
cd backend
alembic current
alembic heads
```

The expected pre-migration head is `0011` when deploying directly from the Phase 10.1 state. If the database is already at `0012`, do not rerun the migration; proceed to post-migration validation. If the current revision is not on the expected chain, stop and investigate before applying anything.

### Step 3 — Apply Alembic migration

```powershell
alembic upgrade head
```

Capture the command output in the deployment record. If the command fails, do not manually edit `alembic_version`. Preserve the error, inspect the database transaction state, and use the rollback procedure only after determining whether the DDL committed.

### Step 4 — Verify the migration record and indexes

```powershell
alembic current
```

Expected result:

```text
0012 (head)
```

Then run:

```sql
SELECT version_num FROM alembic_version;
SHOW INDEX FROM customers WHERE Key_name = 'ix_customers_created_at';
SHOW INDEX FROM suppliers WHERE Key_name = 'ix_suppliers_created_at';
SHOW INDEX FROM stock_movements WHERE Key_name = 'ix_stock_movements_created_at';
```

Each index should appear exactly once. Record the `Cardinality` values for later comparison after statistics refresh.

### Step 5 — Refresh optimizer statistics

After the migration and after any large production data load, run:

```sql
ANALYZE TABLE customers, suppliers, stock_movements, sales, purchases, invoices, payments, sale_items, product_variants;
```

Record the returned status for every table. `ANALYZE TABLE` updates table and index statistics; it does not change application records. Run it in the approved maintenance window because it consumes database resources.

### Step 6 — Deploy application code

Deploy the backend and frontend version that contains Phase 12. The code and schema must be deployed as one release. Restart or reload application workers according to the hosting platform’s safe deployment procedure.

Check:

```text
GET /api/v1/health
GET /api/v1/health/db
```

The database health endpoint must report a connected database before opening the application to users.

### Step 7 — Run authenticated smoke tests

Verify one request for each preset: `today`, `this_week`, `this_month`, and `custom`. Verify a custom range with no records returns an empty report rather than an error. Verify `limit=1` and `offset=1` return correct pagination metadata. Verify a Staff user can read reports but cannot use unrelated management mutations.

Confirm that the frontend `/reports` page loads the summary cards, trend chart, department cards, filters, and detailed tables without browser console errors.

## 5. EXPLAIN plan validation

The following SQL represents the query shapes used by the Phase 12 implementation. Use a representative date range with selective and broad results. Replace the date literals only; keep the predicates unchanged.

### Posted sales revenue aggregation

```sql
EXPLAIN FORMAT=JSON
SELECT DATE(s.sale_date) AS period,
       COUNT(s.id) AS sales_count,
       COALESCE(SUM(s.total_amount), 0) AS sales_revenue
FROM sales AS s
WHERE s.status = 'posted'
  AND s.sale_date >= '2026-01-01 00:00:00'
  AND s.sale_date <  '2026-02-01 00:00:00'
GROUP BY DATE(s.sale_date)
ORDER BY DATE(s.sale_date);
```

The date predicate is deliberately a half-open range. The `DATE()` expression is used for grouping, not for filtering, so MySQL can consider the date index for the range.

### WAC COGS aggregation

```sql
EXPLAIN FORMAT=JSON
SELECT DATE(s.sale_date) AS period,
       COALESCE(SUM(si.quantity), 0) AS units_sold,
       COALESCE(SUM(si.quantity * si.cost_snapshot), 0) AS cogs
FROM sale_items AS si
JOIN sales AS s ON s.id = si.sale_id
WHERE s.status = 'posted'
  AND s.sale_date >= '2026-01-01 00:00:00'
  AND s.sale_date <  '2026-02-01 00:00:00'
GROUP BY DATE(s.sale_date)
ORDER BY DATE(s.sale_date);
```

The plan should use the sale date/status access path and primary-key or indexed foreign-key access to `sale_items.sale_id`. Confirm that the plan does not perform a full scan of unrelated sale history for a narrow date range.

### Paginated sales report

```sql
EXPLAIN FORMAT=JSON
SELECT s.id, s.sale_number, s.sale_date, c.name, s.total_amount, s.status
FROM sales AS s
JOIN customers AS c ON c.id = s.customer_id
WHERE s.status = 'posted'
  AND s.sale_date >= '2026-01-01 00:00:00'
  AND s.sale_date <  '2026-02-01 00:00:00'
ORDER BY s.sale_date DESC, s.id DESC
LIMIT 25 OFFSET 0;
```

Run a second plan with the production maximum `LIMIT 100` and with an offset representative of normal usage. Avoid testing only offset zero; large offsets are discussed below.

### Paginated stock-movement report

```sql
EXPLAIN FORMAT=JSON
SELECT sm.id, sm.created_at, sm.movement_type, sm.quantity,
       sm.unit_cost, pv.sku, p.name, d.name
FROM stock_movements AS sm
JOIN product_variants AS pv ON pv.id = sm.variant_id
JOIN products AS p ON p.id = pv.product_id
JOIN categories AS c ON c.id = p.category_id
JOIN departments AS d ON d.id = c.department_id
WHERE sm.created_at >= '2026-01-01 00:00:00'
  AND sm.created_at <  '2026-02-01 00:00:00'
ORDER BY sm.created_at DESC, sm.id DESC
LIMIT 25 OFFSET 0;
```

This query is the direct consumer of `ix_stock_movements_created_at`.

### Optimizer statistics checks

Use the following queries after `ANALYZE TABLE`:

```sql
SHOW INDEX FROM customers;
SHOW INDEX FROM suppliers;
SHOW INDEX FROM stock_movements;
SHOW INDEX FROM sales;
SHOW INDEX FROM purchases;
SHOW INDEX FROM invoices;
SHOW INDEX FROM payments;

SELECT TABLE_NAME, TABLE_ROWS, DATA_LENGTH, INDEX_LENGTH, UPDATE_TIME
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = DATABASE()
  AND TABLE_NAME IN (
    'customers', 'suppliers', 'stock_movements', 'sales',
    'purchases', 'invoices', 'payments', 'sale_items', 'product_variants'
  );
```

If `EXPLAIN FORMAT=JSON` selects a full scan for a broad date range, that may be reasonable. For a narrow range, investigate stale statistics, low selectivity, data distribution, or a competing join plan before adding indexes. Do not add indexes solely because a query plan contains a scan; validate the plan against actual rows and latency.

## 6. Pagination and query optimization review

### Current pagination contract

Every detailed report endpoint accepts `limit` and `offset`. The API enforces `1 <= limit <= 100` and `offset >= 0`. The frontend requests ten rows at a time. The backend performs a separate `COUNT` query and a page query, then returns `items`, `total`, `limit`, and `offset`.

Most time-based reports use deterministic ordering with a business timestamp followed by the primary key. This prevents unstable ordering when two records share the same timestamp. Inventory is ordered by unique SKU. Customer and supplier reports use `created_at` followed by `id`.

### Strengths

The strategy bounds each response and prevents an untrusted client from requesting an unbounded result set. It also keeps report rows separate from summary aggregates, which prevents the dashboard response from becoming a large data export.

The date predicates use `>= start` and `< end plus one day`. This is safer than applying a date function in the `WHERE` clause because the raw timestamp column remains available for index range access. `DATE(column)` is used only for grouping trend results.

Revenue and COGS are aggregated in separate queries. This is an important correctness and performance decision. A single join between sales and SaleItems could repeat one sale total once for every line item. The separate queries avoid that error and allow each aggregate to use its own access path.

The report rows select only the fields needed by the report table. They do not eager-load full sale, purchase, invoice, or payment histories. This keeps the page query bounded.

### Current limitations

Offset pagination becomes progressively more expensive as `offset` grows because the database must walk past preceding rows. This is acceptable for the current page sizes and operational report use, but it is not the ideal strategy for exporting millions of rows or for very deep pages.

Each page also runs a `COUNT` query. This gives the frontend accurate pagination metadata, but it adds a second query and can be expensive for very broad date ranges. The count is appropriate for the current UI. A future high-volume report export should use an asynchronous export job rather than repeatedly counting and paging through the live request path.

The overview inventory calculation derives current stock by aggregating the full stock-movement ledger. The ledger is the authoritative source and must not be replaced with an untraceable manual stock total. As movement history grows, monitor the aggregation plan and latency. If it becomes a bottleneck, introduce a transaction-maintained summary only through a separately approved production-hardening phase.

The overview currently performs a small, bounded department follow-up for low-stock and out-of-stock counts. The number of departments is fixed by the shared catalog design, so this is not an unbounded per-product N+1 query. It should still be observed in production and consolidated into one grouped query if the catalog architecture later becomes multi-department.

### Recommended production thresholds

Keep the current `limit` cap at 100. Treat repeated requests with offsets in the thousands as a signal for a future keyset-pagination design. Treat report requests whose database time or rows examined grow materially with date-range width as a signal to inspect statistics and plans. Do not solve those symptoms by adding unreviewed indexes or by removing the date filter.

## 7. Rollback procedure

Rollback is required if the migration fails, the index build causes unacceptable impact, or the application release must be reverted.

1. Stop or drain the Phase 12 application version so it does not continue issuing report requests during the rollback.
2. Preserve the migration output, MySQL error, and deployment timestamp.
3. If `alembic current` reports `0012` and the release must return to the Phase 11 schema, deploy the compatible previous application version first.
4. Run:

```powershell
cd backend
alembic downgrade 0011
alembic current
```

5. Confirm the three Phase 12 indexes are absent with `SHOW INDEX`.
6. Re-run the Phase 11 health and regression smoke tests.
7. Do not delete or edit rows in `alembic_version` manually.

Because migration `0012` adds only indexes, its downgrade does not remove business data. It does remove the access paths used by date-filtered customer, supplier, and stock-movement reports, so those reports may become slower after rollback.

## 8. Post-deployment monitoring

For the first production observation window, monitor report request latency by endpoint and date-range width. Monitor database CPU, buffer-pool pressure, rows examined, temporary tables, sort activity, metadata-lock waits, and slow-query-log entries.

The most important production signals are:

- Overview latency for `GET /api/v1/reports/overview`.
- Page latency for each detailed report endpoint.
- The ratio of rows examined to rows returned.
- The frequency of offsets greater than 1,000.
- Growth of `stock_movements` and the inventory subquery time.
- Any change in revenue, COGS, or gross-profit totals compared with the existing Phase 11 financial endpoint for the same range.

Set an alert or operational threshold before release. The exact threshold should be chosen from the production service-level objective rather than invented in this document.

## 9. Validation status and limits

The Phase 12 implementation passed `84` backend tests, with `5` MySQL integration tests skipped because no live MySQL server was available in the validation environment. Frontend TypeScript/Vite build and Python compilation passed. Alembic reports `0012` as the migration head.

The SQL design and migration are prepared for MySQL 8, but live production optimizer statistics, `EXPLAIN FORMAT=JSON` output, table cardinalities, and InnoDB metadata-lock behavior must be validated in the target environment. A staging run with representative data is required before production approval.

## References

[1]: https://dev.mysql.com/doc/refman/8.0/en/explain.html "MySQL 8.0 Reference Manual — EXPLAIN Statement"

[2]: https://dev.mysql.com/doc/refman/8.0/en/analyze-table.html "MySQL 8.0 Reference Manual — ANALYZE TABLE Statement"

[3]: https://dev.mysql.com/doc/refman/8.0/en/optimization-indexes.html "MySQL 8.0 Reference Manual — Optimization and Indexes"

[4]: https://alembic.sqlalchemy.org/en/latest/ops.html "Alembic Operations API"
