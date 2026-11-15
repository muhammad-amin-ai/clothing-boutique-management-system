# Backend Security and Performance Audit

**Project:** Clothing Boutique Management System  
**Scope:** Backend API endpoints, authentication and authorization, database access, migrations `0001`–`0007`, database indexes, and representative MySQL query plans  
**Audit status:** Completed after remediation of the identified dependency vulnerability

## Executive conclusion

The backend has a sound security baseline. The audit found no authentication bypass, authorization bypass, SQL injection path, unsafe password handling, or production error-disclosure issue in the reviewed code. Authentication is enforced through database-backed user lookup, role checks protect all current write workflows, SQL is constructed through SQLAlchemy expressions, and database failures are sanitized before they reach API clients.

One actionable security issue was found and fixed during the audit. `PyJWT 2.10.1` was reported by `pip-audit` with 12 known vulnerability records. The runtime pin is now `PyJWT==2.13.0`, the first version reported by the audit tool as resolving the findings. A second audit reports no known Python vulnerabilities. `npm audit --omit=dev --audit-level=high` reports zero frontend production vulnerabilities, and Bandit reports no findings in `backend/app`.

The principal remaining risks are operational hardening and scale-related query cost. Login has no rate limiting or account-lockout policy, public health endpoints disclose basic application metadata, text search uses leading-wildcard `LIKE` expressions, and several list queries use filesort because their indexes do not match their complete filter-and-order patterns. These are not current correctness failures, but they should be addressed before production-scale deployment.

## API surface and authorization review

The versioned API router registers health, authentication, users, business profile, catalog, inventory, purchasing, and customer endpoints. The current endpoint groups are summarized below.

| Area | Read endpoints | Write endpoints | Authorization result |
| --- | --- | --- | --- |
| Health | Liveness and database health | None | Intentionally public; metadata exposure is noted below |
| Authentication | Current-user lookup | One-time owner setup, login, logout | Setup and login are public; current-user and logout require a valid bearer token |
| Users | User list | User creation | Owner/Admin dependency; owner/admin hierarchy is enforced in the service boundary |
| Business profile | Profile read | Profile create/update | Authenticated reads; Owner/Admin writes |
| Catalog | Department, category, product, and variant reads | Catalog CRUD and deactivation | Authenticated reads; Owner/Admin/Manager writes; Staff is read-only |
| Inventory | Dashboard, variant detail, and movement history | Movement posting | Authenticated reads; Owner/Admin/Manager writes; movement service locks the variant and protects against negative stock |
| Purchasing | Supplier and purchase reads, supplier history | Supplier update and purchase posting | Authenticated reads; Owner/Admin/Manager writes; purchase posting is transactional |
| Customers | List, detail, and Walk-in Customer lookup | Customer create/update | Authenticated reads; Owner/Admin/Manager writes; Staff is read-only |

The customer route order is correct: `/customers/walk-in` is declared before `/customers/{customer_id}`, so the literal Walk-in Customer path is not interpreted as an integer identifier. Customer search, pagination, inactive filtering, email validation, soft deactivation, and protection of the seeded Walk-in Customer are covered by API tests.

The current-user dependency validates the bearer token, requires the `access` token type, extracts the subject, then reloads the user from the database and rejects missing or inactive users. Role authorization uses the database-backed `User.role`, not the role claim in the token. This prevents a stale or tampered role claim from granting privileges.

## Security controls that passed review

The application requires both `JWT_SECRET` and `DB_PASSWORD`; neither has an application-code default. Production mode rejects debug logging, disables the OpenAPI documentation routes, restricts JWT algorithms to HS256, and enforces a five-minute-to-24-hour access-token lifetime. Passwords are hashed with Argon2 and are not included in response schemas.

CORS accepts an explicit origin list and rejects wildcard origins. Credentials are allowed only for those explicit origins. Because the frontend sends JWTs through the `Authorization` header rather than a cookie, the current design does not create the usual cookie-based cross-site request-forgery exposure.

Global error handlers return a consistent error shape. Request validation does not echo submitted values, and SQLAlchemy errors log internal details server-side while returning generic conflict, unavailable, or database-error messages. The per-request database dependency rolls back on exceptions and always closes its session.

Purchase posting and inventory movement posting use explicit transaction boundaries. Inventory movement posting locks the affected variant before reading stock. Purchase posting locks all affected variants before recalculating WAC, creates purchase items and purchase-linked movements in the same transaction, and relies on request rollback for failure paths. The Weighted Average Cost policy is preserved throughout the reviewed code.

## Findings and recommendations

### F-01 — PyJWT dependency vulnerabilities — **Fixed**

The original runtime pin was `PyJWT==2.10.1`. `pip-audit` reported 12 known vulnerability records for that version, with fixes beginning at `2.12.0`, `2.12.1`, and `2.13.0` depending on the record. The dependency is now pinned to `PyJWT==2.13.0`.

Verification after the change reported `No known vulnerabilities found`, and the complete backend suite passed with `63 passed, 0 skipped`. This finding is closed for the audited dependency set.

### F-02 — No login rate limiting or account-lockout policy — **Medium, open hardening item**

The login endpoint validates credentials and inactive-user status, but the reviewed application has no request-rate limiter, failed-attempt counter, progressive delay, or account-lockout policy. A public login endpoint can therefore be subjected to repeated password-guessing attempts. The one-time owner setup is protected by the unique setup slot and is not repeatable, but that control does not rate-limit login.

Before production deployment, add rate limiting at the reverse proxy or API layer, record failed attempts by account and source, and add a bounded temporary backoff. The policy should avoid permanent lockout denial-of-service and should not reveal whether an email address exists.

### F-03 — Public health metadata — **Low, open hardening item**

`GET /health` is intentionally public and returns the application name, version, environment, and timestamp. This is useful for liveness monitoring but exposes deployment metadata to unauthenticated callers. `GET /health/db` is also public and confirms database connectivity.

For production, keep a minimal unauthenticated liveness response and move version/environment details behind an authenticated or internal health endpoint. Restrict database health checks to internal monitoring if the deployment topology permits it.

### F-04 — Leading-wildcard text search — **Medium performance item at scale**

Customer, catalog, inventory, category, and purchase searches construct patterns such as `%term%`. A B-tree index cannot efficiently seek to the beginning of a leading-wildcard pattern. The customer search plan still uses the active-status index for the boolean predicate but evaluates the text predicates as a residual filter and performs a filesort.

For a small boutique dataset this is acceptable. At larger volumes, choose a deliberate search strategy. MySQL full-text indexes are suitable for natural-language product and customer-name searches, while normalized searchable columns or exact/prefix search are better for SKU, barcode, phone, email, and purchase-number lookups. Do not add indexes blindly without measuring the selected search semantics.

### F-05 — Several list indexes do not cover the full order — **Medium performance item at scale**

The physical index inventory is present and valid, but some indexes cover filters without covering the requested ordering:

- Customers use `(is_active, name)` while the query orders by `(is_walk_in DESC, name, id)`. MySQL uses the active index and reports `Using filesort`.
- Products use `(category_id, is_active)` while the query orders by `(name, id)`. MySQL uses the filter index and reports `Using filesort`.
- Product variants use `(product_id, is_active)` while the query orders by `(color, size, id)`. MySQL uses the filter index and reports `Using filesort`.
- Unfiltered purchases scan `ix_purchases_status_date` and report `Using filesort` because the query does not constrain `status` and orders by `(purchase_date DESC, id DESC)`.

The supplier active-list query uses its composite index without filesort. Supplier-specific purchase history uses `(supplier_id, purchase_date)` with a backward index scan. Variant movement history uses `(variant_id, created_at)` with a backward index scan. These two high-value history paths are indexed appropriately.

Recommended index changes should be validated against real cardinalities before migration. Candidate indexes are `(is_active, is_walk_in, name, id)` for customers, `(category_id, is_active, name, id)` for product catalog filtering, `(product_id, is_active, color, size, id)` for variant lists, and `(purchase_date, id)` for the default purchase history path. These may duplicate or increase write cost, so they should be introduced only after observing production query frequency.

### F-06 — Inventory aggregation scales with the complete ledger — **Medium performance item at scale**

Inventory list and dashboard queries aggregate all stock movements by variant before applying pagination. The ledger index `(variant_id, created_at)` supports variant history and allows an index scan for the aggregation, but the work remains proportional to the number of movement rows. Dashboard results are then materialized into Python to calculate totals by department and stock state.

The current design is correct and preserves the ledger as the source of truth. At higher transaction volumes, add a maintained variant-stock summary or a carefully controlled materialized summary table. The summary must be updated in the same transaction as the ledger movement and reconciled periodically. This optimization must not change WAC or replace the ledger history.

### F-07 — Offset pagination degrades for deep pages — **Low performance item**

Catalog, inventory, purchasing, and customer lists use `LIMIT/OFFSET`. This is simple and appropriate for the current UI, but deep offsets require the database to scan and discard earlier rows. If list sizes grow materially, replace deep-page navigation with keyset pagination based on stable ordering keys such as `(name, id)` or `(purchase_date, id)`.

## Physical database index inventory

The complete migration chain was applied to the dedicated `boutique_test` database, and `information_schema.STATISTICS` was inspected. The following indexes were physically present.

| Table | Index coverage |
| --- | --- |
| `users` | Primary key; unique email; unique owner setup slot |
| `business_profiles` | Primary key; singleton semantics are enforced by application/migration design |
| `departments` | Primary key; unique department code |
| `categories` | Primary key; unique department/name; department/active composite index |
| `products` | Primary key; category/active composite index |
| `product_variants` | Primary key; unique SKU; unique barcode; product/active composite index |
| `stock_movements` | Primary key; variant/created composite; reference-type/reference-id composite; purchase/purchase-item composite; foreign-key support indexes |
| `suppliers` | Primary key; unique name; active/name composite index |
| `purchases` | Primary key; unique purchase number; supplier/date composite; status/date composite; foreign-key support indexes |
| `purchase_items` | Primary key; purchase index; variant index |
| `customers` | Primary key; active/name composite; foreign-key support index |

No orphaned Phase 7 table or missing customer index was found. The migration chain is linear from `0001` through `0007`, with `0007` as the only head.

## Verification performed

The complete backend test suite passed with `63 passed, 0 skipped`. The frontend production build had previously passed TypeScript checking and Vite bundling. `pip-audit` reports no known vulnerabilities after the PyJWT update. `npm audit --omit=dev --audit-level=high` reports zero production vulnerabilities. Bandit completed with no findings in the backend application package.

Representative MySQL plans were checked for customer search and ordering, supplier lists, purchase history, product and variant lists, movement history, and stock aggregation. The plans confirmed that supplier history and movement history use their intended composite indexes, while the filesort and wildcard-search findings above are genuine scale considerations.

The audit used the dedicated `boutique_test` database for physical migration and index checks. A direct Alembic command uses `DB_NAME`, not `TEST_DB_NAME`; after that distinction was identified, the audit-only upgrade of the empty application database was downgraded back to the baseline. The application database was left with only its baseline `alembic_version` table, and the dedicated test database contains the audited schema at revision `0007`.

## Final assessment

The current code is suitable for continued development and controlled testing. No critical or high-severity application-code vulnerability remains after the PyJWT update. Before production deployment, the most important next steps are login abuse controls, internalization or minimization of public database health metadata, and measured index/search improvements based on representative data volumes. The current schema and transaction design provide a safe foundation for those changes.

## References

[1]: https://owasp.org/API-Security/ "OWASP API Security Top 10"

[2]: https://dev.mysql.com/doc/refman/8.0/en/using-explain.html "MySQL 8.0 EXPLAIN Statement"

[3]: https://pypi.org/project/pip-audit/ "pip-audit Project Documentation"
