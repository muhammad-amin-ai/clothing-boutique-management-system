# Phase 12 Load, Security, Access-Control, and Deep Project Audit

**Audit scope:** Phase 12 Reports & Analytics and its dependencies through Phase 1–12  
**Audit date:** 2026-09-20  
**Migration head reviewed:** `0012`  
**Financial method reviewed:** WAC-based historical SaleItem cost snapshots  
**Author:** Manus AI

## Executive conclusion

The Phase 12 report implementation is functionally consistent with the existing single-boutique architecture. The revenue and COGS calculation path uses separate database aggregates, preserves WAC snapshots, applies posted-sale filters, and returns correct totals under a deterministic high-volume benchmark.

The benchmark used **100,000 posted sales and 300,000 SaleItems** across one year. The expected totals were preserved under eight concurrent summary queries. The monthly summary had a warm-up time of **0.432 seconds**, a concurrent median of **0.540 seconds**, and a maximum observed query time of **0.628 seconds** on the sandbox’s file-backed SQLite benchmark. This is useful evidence for query behavior, but it is **not a production MySQL performance result**. MySQL 8 was unavailable, so the benchmark did not validate InnoDB execution plans, network latency, buffer-pool behavior, metadata locks, or production cardinalities.

The most important security finding is architectural: **the project has user roles but no tenant or organization boundary**. There is no `tenant_id`, `organization_id`, `business_id`, or equivalent ownership key on sales, purchases, inventory, customers, suppliers, invoices, payments, or products. The business profile is a singleton. Therefore, the report endpoints can authenticate users and apply role policy, but they cannot provide true tenant isolation. If the product is intentionally single-boutique and deployed as one isolated database per business, this is a deployment model constraint. If multiple businesses will share one database, Phase 12 is not tenant-safe and must not be marketed as multi-tenant.

## 1. Test environment and evidence

### Available environment

The sandbox had no live MySQL server, no running listener on port `3306`, and no Docker runtime. The MySQL integration tests therefore remained skipped. The completed backend suite produced:

```text
87 passed, 5 skipped, 2 warnings
```

The five skipped tests are the existing MySQL integration tests. They were skipped because the MySQL test database was unreachable. The frontend build and Python compilation had passed before this audit, and the audit harness and security tests also compiled successfully.

### New audit evidence

The following artifacts were created for repeatability:

- `backend/tools/load_test_financial_reports.py` — deterministic 100,000-sale/300,000-item benchmark harness.
- `backend/tests/test_reports_security_audit.py` — authentication, role, pagination-bound, read-only surface, and cross-user visibility tests.

The benchmark deliberately uses a deterministic synthetic dataset because the requested task requires high-volume simulated production data. Its results must not be interpreted as observed production traffic.

## 2. High-volume revenue and COGS load test

### Dataset

| Measure | Value |
| --- | ---: |
| Posted sales | 100,000 |
| SaleItems | 300,000 |
| Items per sale | 3 |
| Date span | 365 days |
| Concurrent summary workers | 8 |
| Backend | File-backed SQLite with WAL, not MySQL |

Every sale had three WAC cost snapshots: `300.00`, `305.00`, and `310.00`. The sale revenue was `1,530.00`, and the COGS was `915.00` per sale.

### Correctness results

The summary results were consistent in the warm-up, parallel, and daily-grouped runs:

| Metric | Result |
| --- | ---: |
| Sales count | 100,000 |
| Units sold | 300,000 |
| Sales revenue | 153,000,000.00 |
| COGS | 91,500,000.00 |
| Gross profit | 61,500,000.00 |
| Monthly periods | 12 |
| Daily periods | 365 |
| Parallel reports matched expected totals | Yes |

The arithmetic is consistent with the implemented financial architecture:

```text
Gross Profit = Sales Revenue - WAC-based COGS
             = 153,000,000.00 - 91,500,000.00
             = 61,500,000.00
```

### Timing results

| Run | Result |
| --- | ---: |
| Dataset seed | 4.680 seconds |
| Warm-up monthly report | 0.432 seconds |
| Eight-query parallel wall time | 0.632 seconds |
| Parallel query median | 0.540 seconds |
| Parallel query maximum | 0.628 seconds |
| Daily grouped report | 0.427 seconds |

The parallel results were `[0.511, 0.454, 0.504, 0.568, 0.628, 0.501, 0.606, 0.626]` seconds. All eight reports returned identical financial totals.

### Query-plan evidence from the benchmark database

The SQLite plans used the intended indexes:

```text
Revenue: SEARCH sales USING INDEX ix_sales_status_date (status=? AND sale_date>? AND sale_date<?)
COGS:    SEARCH sales USING COVERING INDEX ix_sales_status_date (...)
         SEARCH sale_items USING INDEX ix_sale_items_sale (sale_id=?)
```

The plans also used a temporary B-tree for daily grouping. That is expected when grouping by `DATE(sale_date)`. The production MySQL equivalent must be checked with `EXPLAIN FORMAT=JSON` because SQLite and MySQL have different optimizer behavior.

### Load-test interpretation

The report query shape is healthy for this benchmark size. The most important correctness decision is the separation of revenue and COGS aggregation. Revenue is aggregated at the sale level, while COGS joins SaleItems and multiplies quantity by each immutable WAC snapshot. This prevents multi-line sales from multiplying revenue.

The benchmark does not prove a production service-level objective. It excludes HTTP serialization, authentication lookup, network latency, MySQL connection pooling, InnoDB buffer-pool state, concurrent writes, replication, and production hardware. A MySQL benchmark must be run with a production-like data copy before capacity approval.

## 3. Report endpoint security and access-control audit

### Endpoint inventory

The Phase 12 report surface consists of:

```text
GET /api/v1/reports/overview
GET /api/v1/reports/{report_name}
```

Supported report names are sales, purchases, inventory, stock movements, Women's inventory, Men's inventory, customers, suppliers, invoices, and payments.

Both routes depend on `CurrentUser`. The dependency validates the Bearer token, verifies the JWT type and subject, loads the user, and rejects missing, invalid, expired, or inactive-user tokens.

### Authentication results

The targeted security tests confirmed:

- Missing Bearer tokens return `401`.
- Invalid Bearer tokens return `401`.
- Unknown report names are rejected with validation failure.
- `limit=0` is rejected.
- `limit=101` is rejected.
- Negative offsets are rejected by the endpoint constraint.
- Report routes are read-only; POST requests are rejected with `405`.

The endpoint parameter contract is appropriately bounded at `1 <= limit <= 100` and `offset >= 0`.

### Role results

Owner, Admin, Manager, and Staff users were each able to read the overview and sales report. All roles were denied mutation because the report surface exposes GET routes only.

This behavior is consistent with the current interpretation that Staff users are read-only users. It is not a role-restricted financial report policy. The endpoint uses authentication only and does not call `require_roles`.

This should be treated as a policy decision:

- If every authenticated employee may view financial and customer information, the current behavior is acceptable but should be documented explicitly.
- If only Owner, Admin, and Manager should view revenue, COGS, gross profit, payment, supplier, or customer reports, the current behavior is too permissive.

The report rows include potentially sensitive data such as customer phone/email, supplier phone/email, payment references, invoice balances, and financial totals. The current backend does not apply field-level redaction for Staff.

### Tenant-isolation result

True tenant isolation failed as an architectural capability because no tenant boundary exists.

The project-wide scan found no `tenant_id`, `organization_id`, `business_id`, or equivalent ownership key on the business records used by reports. Existing `created_by_id` fields identify the user who created a record, but they do not identify a business tenant and cannot be used as tenant isolation. A user can create records for another user in the same database, and all authenticated users query the same global tables.

The audit test demonstrated the current behavior: a second authenticated user received the same report summary as the owner for the seeded data. This is expected for the current single-business architecture, but it is not tenant isolation.

**Security classification:**

| Deployment model | Assessment |
| --- | --- |
| One isolated database per boutique | Tenant boundary is supplied by infrastructure/database separation; report code is compatible with this model. |
| Multiple boutiques sharing one database | Not safe. Reports and all existing business APIs require tenant ownership columns and scoped queries before shared-database deployment. |
| One application with selectable business profiles in one database | Not safe. The current singleton business profile and global foreign keys do not support this model. |

## 4. Pagination and query review

### Strengths

The API enforces a maximum page size of 100. This prevents an untrusted client from requesting an unbounded report response.

The page service runs a count query and a bounded page query. It returns `items`, `total`, `limit`, and `offset`, which makes the frontend pagination behavior deterministic.

Time-based reports filter with a half-open interval:

```text
column >= start_of_start_date
column <  start_of_end_date_plus_one_day
```

This preserves the raw timestamp column in the predicate and is more index-friendly than applying a date function to the filtered column.

Sales, purchases, invoices, payments, and stock movements use stable ordering based on the business timestamp plus the primary key. Inventory uses SKU ordering. Customer and supplier reports use creation timestamp plus primary key. The tie-breaker avoids records jumping between pages when timestamps are identical.

Revenue and COGS use separate aggregates. This prevents a multi-line sale join from multiplying sale-level revenue.

### Limitations

Offset pagination becomes slower at high offsets because the database must walk past preceding rows. It is acceptable for normal operational pages but should not be used for deep paging through millions of rows or for exports.

Every detailed report page performs a count query in addition to the data query. This is appropriate for accurate UI pagination, but a broad report range causes two database operations. Large exports should use an asynchronous export workflow rather than repeated synchronous paging.

The overview inventory summary aggregates the full stock-movement ledger to derive current stock. This is correct and traceable, but its cost grows with ledger history. The database plan and latency must be monitored as the movement table grows.

The report overview performs department-level follow-up queries for low-stock and out-of-stock counts. The current two-department architecture bounds this behavior. If departments become configurable or numerous, consolidate these counts into one grouped query.

## 5. Deep project-wide security findings

### Finding A — Tenant boundary absent

**Severity:** Critical for shared-database multi-tenant deployment; not applicable to isolated single-business deployment.

The current design has a singleton business profile and globally scoped business tables. Phase 12 inherits this behavior. Do not deploy multiple businesses into one database until a future approved phase adds tenant ownership to every report source and enforces tenant scope in every service and query.

### Finding B — Report read access is broad

**Severity:** Medium, depending on business policy.

Every authenticated role can view financial, customer, supplier, invoice, and payment report data. Backend authentication is present, but report-specific role authorization and field-level redaction are absent.

### Finding C — No rate limiting on report endpoints

**Severity:** Medium for internet-exposed deployment.

The reviewed code contains no report-specific rate limit, request budget, or asynchronous export boundary. A user can repeatedly request the overview, causing several aggregate queries per request. Network-level authentication does not prevent an authenticated account from overloading the report service.

### Finding D — No production MySQL verification yet

**Severity:** High for production readiness, not necessarily a code defect.

The MySQL integration tests, MySQL `EXPLAIN FORMAT=JSON`, `ANALYZE TABLE`, InnoDB lock behavior, and production cardinality estimates remain unverified because no MySQL server was available. The SQLite plans cannot substitute for MySQL plans.

### Finding E — Stateless logout and no audit-log phase yet

**Severity:** Medium for high-assurance environments.

Logout clears the client token, but the backend access token remains valid until expiry. Audit logs and advanced permissions are explicitly planned for Phase 13. This is a known project boundary, not a Phase 12 regression.

### Finding F — Security tests do not prove multi-tenant safety

**Severity:** High for a shared-database design.

The new tests prove authentication, input limits, role read behavior, and current global visibility. They cannot prove isolation because the schema does not represent separate tenants. Tenant tests can only be meaningful after a tenant ownership model exists.

## 6. Recommended actions before production

### Required before shared-database multi-tenancy

1. Introduce an explicit tenant or organization model and define the ownership relationship for the business profile.
2. Add non-null tenant ownership keys to every report source: departments, categories, products, variants, customers, suppliers, purchases, stock movements, sales, sale items, invoices, invoice items, payments, and users or memberships as appropriate.
3. Add composite indexes beginning with tenant ownership and report filter columns, such as `(tenant_id, sale_date, status)` and `(tenant_id, payment_date)`.
4. Scope every service query, report aggregate, lookup, mutation, and detail endpoint by the authenticated tenant.
5. Add cross-tenant negative tests that seed two tenants with overlapping identifiers and prove that every endpoint returns only the caller’s tenant rows.
6. Define tenant-aware uniqueness constraints. Global sale-number, invoice-number, SKU, and email uniqueness may be incorrect once multiple tenants share a database.

### Required before a single-business public deployment

1. Run the benchmark and report smoke tests against a representative MySQL 8 staging copy.
2. Run `ANALYZE TABLE` and capture `EXPLAIN FORMAT=JSON` output for revenue and COGS queries.
3. Decide whether Staff may view financial totals, customer/supplier contact information, payment references, and invoice balances. Enforce the decision in backend dependencies and response mappers.
4. Add report request metrics and a rate limit or request budget for authenticated report clients.
5. Establish a maximum permitted date range for interactive reports or provide an asynchronous export path.
6. Monitor inventory-ledger aggregation latency and define a threshold for a future summary strategy.
7. Run MySQL integration tests as a release gate rather than allowing them to remain skipped in the production approval environment.

## 7. Final assessment

**Financial correctness:** Passes the deterministic high-volume benchmark and preserves the WAC architecture.  
**Pagination safety:** Passes bounded pagination and stable ordering review; large-offset scaling remains a known limitation.  
**Authentication:** Passes targeted report authentication tests.  
**Role behavior:** All authenticated roles can read reports; this is read-only but may be broader than required.  
**Tenant isolation:** Not implemented. Safe only with one isolated database per business, not shared-database multi-tenancy.  
**Production MySQL performance:** Not yet proven because live MySQL was unavailable.  
**Project-wide status:** Existing phase boundaries are preserved. No Expenses module, FIFO costing, or COGS replacement was introduced.

## References

[1]: https://dev.mysql.com/doc/refman/8.0/en/explain.html "MySQL 8.0 Reference Manual — EXPLAIN Statement"

[2]: https://dev.mysql.com/doc/refman/8.0/en/analyze-table.html "MySQL 8.0 Reference Manual — ANALYZE TABLE Statement"

[3]: https://dev.mysql.com/doc/refman/8.0/en/optimization-indexes.html "MySQL 8.0 Reference Manual — Optimization and Indexes"

[4]: https://fastapi.tiangolo.com/tutorial/security/ "FastAPI Security Documentation"
