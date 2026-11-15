# Project Status

## Current phase

**Historical baseline:** this file began as the Phase 10 status record. The current implementation has also completed Phases 11–14, prepared Phase 15 deployment assets, and completed Phase 16 quality assurance. External production deployment has not been performed.

**Current status:** Phase 14 production hardening is complete, Phase 15 deployment is prepared but not externally deployed, and Phase 16 quality assurance is complete with 116 live-MySQL tests passing.

Phase 1 remains preserved as the foundation. Phase 2 was implemented directly on top of the completed Phase 1 ZIP codebase without replacing the existing health endpoints, configuration validation, error handling, database session setup, frontend layout, or system-status functionality.

## Phase 2 delivered

The backend now includes a migration-backed `User` model with unique email, full name, Argon2 password hashes, active status, role, timestamps, and last-login tracking. Supported roles are `Owner`, `Admin`, `Manager`, and `Staff`.

Authentication includes one-time initial owner setup, login, signed short-lived JWT access tokens, current-user lookup, protected API dependencies, backend role authorization, and a stateless logout strategy. Logout clears the client token; access tokens are short-lived and are not treated as server-side sessions.

The frontend now includes persisted authentication state, bearer-token injection, expired-session handling, a login page, protected application routes, user identity/role display, and a sign-out control. The existing dashboard and system-status pages remain available after authentication.

## Phase 3 delivered

The backend now includes a singleton, migration-backed `BusinessProfile` with business name, business type, logo URL/storage-path foundation, phone/contact information, email, address, currency, timezone, and timestamps. The Phase 3 migration seeds the editable development example `Luxe Threads Boutique`, `Clothing Boutique`, and `PKR`; these are data values, not business logic.

Authenticated users can read the profile. Owners and Admins can create or update it through `GET` and `PUT /api/v1/business-profile`. The API validates required names, optional contact fields, email, phone format, three-letter currency codes, and field lengths. Managers and Staff receive read-only access.

The frontend includes a protected Business settings page with editable profile fields for Owners/Admins, read-only rendering for other roles, development defaults, logo URL preview, validation feedback, save feedback, and API error handling. Actual managed file upload/storage remains a later infrastructure concern; the database/API foundation is present.

## Phase 4 delivered

The catalog uses one shared architecture for both departments: `Department → Category → Product → ProductVariant`. The migration creates Women’s and Men’s departments and editable development categories without duplicating product tables or business logic. Product variants hold size, color, unique SKU, optional unique barcode, purchase price, selling price, and active/inactive status. No stock quantity or stock movement fields were added in this phase.

The backend provides authenticated department/category/product/variant CRUD, soft deactivation through active flags, Owner/Admin/Manager write permissions, Staff read-only access, unique SKU and barcode validation, category/department relationship validation, and product search/filtering by text, department, category, and active state. Product responses include their variant records for catalog management.

The frontend provides one Product catalog page with Women’s and Men’s views, category filtering, product search, configurable category creation/toggling, product create/edit/deactivate, and variant create/edit/deactivate. The same page and components serve both departments.

## Phase 5 delivered

Inventory is variant-level and ledger-backed. The `StockMovement` table supports Opening Stock, Purchase, Sale, Sale Return, Purchase Return, Stock Adjustment In, and Stock Adjustment Out, with source/reference fields, notes, timestamps, and the posting user. Current stock is calculated from signed movement history rather than manually edited quantity fields. Outbound movements are rejected when they would make stock negative.

Each variant now stores a configurable low-stock threshold and a persisted weighted-average unit cost. Inbound movements require a unit cost and recalculate WAC using existing quantity/value plus received quantity/value with PKR two-decimal rounding. Outbound movements preserve the average cost for SaleItem snapshots.

The backend provides authenticated inventory list, detail, movement-history, movement-posting, and dashboard APIs with search, department/category filtering, low-stock/out-of-stock filtering, pagination, role-protected writes, and transaction-scoped variant locking. The frontend provides an Inventory page with dashboard metrics, Women’s and Men’s views, stock filters, pagination, movement history, and manual movement posting for authorized roles.

The Phase 2 API surface is:

| Method | Endpoint | Access | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/setup` | Public, one-time only | Create the initial Owner and return a token |
| `POST` | `/api/v1/auth/login` | Public | Authenticate a user and return a JWT |
| `GET` | `/api/v1/auth/me` | Authenticated | Return the current user |
| `POST` | `/api/v1/auth/logout` | Authenticated | Acknowledge client-side token logout |
| `GET` | `/api/v1/users` | Owner/Admin | List users |
| `POST` | `/api/v1/users` | Owner/Admin | Create users within role permissions |

## Security and authorization notes

Passwords are never returned by API responses. Passwords are hashed with Argon2. JWT secrets are environment variables and have no application-code default. The backend, not only the frontend, enforces authentication and role permissions. Admin users can create Manager and Staff users; only the Owner can create an Owner or Admin. Inactive users cannot authenticate or use an existing token.

The logout implementation is intentionally stateless for Phase 2: the browser removes its access token, and the backend does not maintain a token blacklist. This keeps the scope limited to authentication and users. A future security-hardening phase can add refresh-token rotation or server-side revocation if the business requires it.

## Costing decision carried forward

The permanent costing method is **Weighted Average Cost (WAC)**. Phase 5 establishes the variant average-cost field and recalculation logic; all future Purchasing, Sales, SaleItem, COGS, Gross Profit, and Reports work must preserve the WAC decision documented in `weighted-average-cost-decision.md`. FIFO/LIFO logic must not be introduced.

## Phase 6 delivered

Supplier profiles now support contact information, active status, duplicate-name validation, and role-protected management APIs. Purchases are posted as migration-backed records with purchase items preserving original quantities and unit costs. Posting a purchase locks the affected variants, recalculates Weighted Average Cost, increases inventory through purchase-linked stock movements, and commits the purchase, items, stock, and WAC update as one transaction. Purchase history can be filtered by supplier, and the frontend provides supplier creation, purchase posting, variant selection, and purchase history.

## Phase 7 delivered

Customer profiles now support required names, optional phone/email/address/notes, active status, search, pagination, detail lookup, and role-protected management APIs. Migration `0007` creates the customer table and seeds a protected Walk-in Customer record. Customer detail responses expose sales and invoice history foundations, with sales now implemented and payments remaining outside scope. The frontend provides customer search, list, create/edit forms, detail views, walk-in access, active-state management, and history panels.

## Phase 8 delivered

Sales are migration-backed records with customer or Walk-in Customer selection, unique sale numbers, sale dates, exact product-variant lines, quantity, selling price, per-line discount, subtotal, discount total, total amount, notes, and posted status. Sale posting locks all affected active variants, validates available ledger-derived stock before writing, creates SaleItems with the applicable Weighted Average Cost snapshot, reduces only the selected variant stock through sale-linked outbound movements, and commits the sale, items, and movements as one transaction. Duplicate variants, inactive variants, insufficient stock, invalid discounts, inactive customers, duplicate sale numbers, and failed commits are rejected without a partial sale.

The frontend provides a protected Sales page with customer and Walk-in selection, exact product/variant selection showing size, color, SKU, available stock, selling price, editable price, discount, calculated totals, loading/error/empty states, sales search/history, and sale detail with WAC cost snapshots. Invoicing, payments, COGS reporting, and gross-profit reporting remain outside Phase 8.

## Phase 9 delivered

Invoices are strictly connected to actual posted sales through a one-to-one foreign-key relationship. Creating an invoice requires an existing posted sale, copies the sale customer, invoice date, totals, and sale items, and stores immutable product-variant, quantity, unit-price, discount, subtotal, and line-total snapshots. Duplicate invoice numbers, duplicate invoices for a sale, missing sales, and non-posted sales are rejected. Invoice APIs provide creation, searchable history, detail retrieval, and authenticated PDF download. The PDF is generated from the invoice record and the configurable business profile using ReportLab.

The frontend provides a professional Invoices & Billing page with sale-linked invoice creation, invoice number/date/notes, customer and sale history, detail viewing, print support, and PDF opening. Payment processing, amount paid, remaining balance, and payment status are intentionally not implemented in Phase 9.

## Phase 10 delivered

Payments are migration-backed records linked to invoices. Supported payment methods are Cash, Bank Transfer, Card, and Other. Each invoice stores its accumulated amount paid and payment status (`unpaid`, `partially_paid`, or `paid`), while remaining amount is always derived as `total_amount - amount_paid` in the service response. Payment posting locks the invoice, reconciles the invoice aggregate against the signed payment ledger, requires a globally unique idempotency key, rejects voided invoices and overpayments, updates the invoice aggregate/status, creates the payment record, and commits the complete operation transactionally.

Authenticated users can view invoice payment history. Owners, Admins, and Managers can post or reverse payments; Staff remains read-only. Reversals are linked negative ledger entries requiring a reason and cannot be repeated for the same payment. The frontend invoice page shows total, amount paid, remaining amount, payment status, signed payment history, idempotent payment submission, and a protected reversal action. The invoice PDF includes paid and remaining amounts.

## Phase 11 delivered

COGS and gross profit are calculated from actual posted sales. Sales revenue uses each posted Sale's net `total_amount`; COGS uses each SaleItem's immutable Weighted Average Cost snapshot multiplied by its sold quantity; gross profit is revenue minus COGS. Current variant average cost is never used to recalculate historical sales. This preserves the permanent WAC decision and the traceability chain `Purchase Item → WAC update → SaleItem cost snapshot → COGS → Gross Profit`.

The authenticated `GET /api/v1/financial-reports/gross-profit` endpoint supports optional inclusive `start_date` and `end_date` filters and `group_by=day|month`. It returns total sales count, units, revenue, COGS, gross profit, gross margin percentage, and period detail. The frontend provides a protected Gross Profit page with real filters, summary cards, daily/monthly detail, and explicit WAC methodology. No Expenses, operating expenses, net profit, or manually entered profit values were added.

## Verification

- Backend Phase 10 verification: `76 passed, 5 skipped` in the isolated SQLite/API test environment. The five MySQL integration tests were skipped because MySQL was unavailable; the five skips are explicitly reported with reasons. Tests cover idempotent retries, conflicting keys, aggregate reconciliation blocking, payment reversals, reversal retries, and commit-failure rollback. A manual two-thread duplicate-submission harness returned `201/201` with exactly one persisted `100.00` payment.
- Backend Phase 11 verification: `81 passed, 5 skipped` after replacing in-memory COGS loading with separate database-side revenue and SaleItem WAC aggregates, adding a multi-line revenue regression test, and retaining the end-to-end purchase → inventory/WAC → sale → invoice → payments → COGS/gross-profit test. The complete pipeline verified PKR 1,000.00 revenue, PKR 600.00 COGS, PKR 400.00 gross profit, 40.00% margin, two payment records, and a fully paid invoice. The five MySQL integration tests remain skipped because MySQL was unavailable.
- Phase 12 reports and analytics verification: `84 passed, 5 skipped, 2 warnings`. The new report tests cover Today, This week, This month, and Custom range filters; financial summaries; Women's/Men's inventory summaries; all paginated report categories; authentication; and empty-page behavior. Frontend TypeScript/Vite build and Python compilation passed. The five MySQL tests remain skipped because MySQL was unavailable.
- Frontend: `npm run build` passed, including TypeScript checking and Vite production bundling.
- Authentication tests cover one-time owner setup, password policy, login success/failure, protected routes, JWT rejection, current-user response privacy, logout, and Owner/Admin/Staff authorization.
- The Alembic head is revision `0012`, which adds report date-filter indexes for customers, suppliers, and stock movements after the Phase 10.1 payment reliability migration. Downgrades now refuse to delete non-empty payment data or signed reversals. Live MySQL upgrade/downgrade and InnoDB lock verification were not available in the current environment.
- Business profile tests cover authentication, Owner/Admin update permissions, Manager read-only access, persistence, development defaults through migration SQL, and invalid currency/phone validation.
- Catalog tests cover CRUD, variant price/SKU/barcode validation, department/category filtering, product search, and Manager/Staff authorization.
- Inventory tests cover all seven movement types, WAC recalculation, movement traceability, insufficient-stock rollback behavior, low/out-of-stock filtering, dashboard metrics, and inventory authorization. Purchasing tests cover supplier creation, purchase posting, variant stock/WAC updates, purchase-linked movement traceability, supplier history, duplicate-number protection, invalid later-line rollback, and multi-line commit-failure rollback. Customer tests cover profile CRUD, search, email validation, soft deactivation, walk-in protection, history foundations, and Staff read-only access. Sales tests cover exact-variant stock reduction, sale totals and discounts, insufficient-stock rejection, invalid-line rollback, duplicate sale numbers, WAC snapshots across later purchases, Staff read-only access, sale movement traceability, and commit-failure rollback. Invoice tests cover posted-sale linkage, immutable snapshots, duplicate-sale and duplicate-number protection, searchable history, Staff authorization, and valid PDF output.

## Phase 13 delivered

Phase 13 adds the migration-backed `audit_logs` table, transactional audit recording for catalog, inventory, purchasing, sales, invoices, payments, business settings, and user/permission changes. The protected `/api/v1/audit-logs` endpoint is available to Owner and Admin users with bounded pagination and filters. User updates now enforce role hierarchy and active-state safety. Financial reports are restricted to Owner, Admin, and Manager roles; Staff remains read-only for operational records.

## Phase 14–16 status

Phase 14 production hardening is complete. Phase 15 provides Docker, HTTPS, migration, backup, restore, monitoring, and rollback deployment assets, but no external production deployment was performed. Phase 16 added reliability-contract tests and completed a full live-MySQL quality pass. The final result was 116 passed tests, clean Ruff lint and formatting, successful compilation, a single Alembic head at `0013`, successful frontend typecheck/build, and no known vulnerabilities reported by the available Python and npm dependency audits.

Reports, Sales Revenue, COGS, Gross Profit, and Gross Margin are implemented. No Expenses or operating-expense reporting was added. Remaining operational limitations include stateless access-token logout, infrastructure-level rate limiting, lack of tenant isolation, and the absence of a dedicated browser automation suite.
