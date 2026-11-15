# Clothing Boutique Management System

A production-oriented web-based management system for a clothing boutique, designed to manage inventory, purchasing, customers, sales, invoicing, payments, and gross-profit reporting in one integrated application.

## Project Overview

The system is being built as a complete boutique management platform with a strong focus on inventory accuracy, traceable stock movements, sales management, and financial visibility.

The application will support both **Women's** and **Men's** clothing through a shared product architecture while keeping their inventory clearly separated in the user interface.

### Core Business Flow

```text
Supplier
   ↓
Purchase
   ↓
Inventory
   ↓
Customer
   ↓
Sale
   ↓
Invoice
   ↓
Payment
   ↓
COGS
   ↓
Gross Profit
   ↓
Reports
```

### Financial scope

Sales Revenue → COGS → Gross Profit. There is intentionally **no** Expenses / Operating Expenses module; net profit is outside the current scope.

## Current Status

**Phase 1 - Foundation & Project Architecture: complete.**
**Phase 2 - Authentication & Users: complete.**
**Phase 3 - Boutique / Business Setup: complete.**
**Phase 4 - Departments, Categories & Products: complete.**
**Phase 5 - Inventory Management: complete.**
**Phase 6 - Suppliers & Purchasing: complete.**
**Phase 7 - Customers: complete.**
**Phase 8 - Sales: complete.**
**Phase 9 - Invoicing & Billing: complete.**
**Phase 10 - Payments: complete.**
**Phase 11 - COGS & Gross Profit: complete.**
**Phase 12 - Reports & Analytics: complete.**
**Phase 13 - Audit Logs & Advanced Permissions: complete.**
**Phase 14 - Production Hardening: complete.**
**Phase 15 - Production Deployment: deployment assets prepared; external deployment not performed.**
**Phase 16 - Quality Assurance and Reliability: complete; 116 backend tests passed against live MySQL.**

What exists today:

* FastAPI backend with `/api/v1`, health endpoints, CORS, and a consistent error format
* MySQL 8 connection through SQLAlchemy 2.x, with all application tables managed by Alembic migrations
* Environment-based configuration (`.env` / `.env.example`)
* React + TypeScript + Vite + Tailwind frontend with routing, a sidebar layout, an Axios API client, and a live system-status page
* Pytest/HTTPX test suite (unit tests plus MySQL integration tests)
* Docker Compose file for a local MySQL 8 database
* User model with Owner, Admin, Manager, and Staff roles
* Argon2 password hashing, one-time Owner setup, JWT login, current-user lookup, and stateless logout
* Backend-enforced authentication and role authorization for user-management endpoints
* Frontend authentication state, login page, protected routes, role display, and sign-out control
* Alembic migration `0002` for the `users` table
* Configurable singleton business profile with business name, type, logo foundation, contact details, address, currency, timezone, and migration `0003`
* Protected Business settings page with Owner/Admin editing and Manager/Staff read-only access
* Development profile seed: `Luxe Threads Boutique`, `Clothing Boutique`, `PKR` (editable through the application)
* Shared Women’s/Men’s department, category, product, and product-variant catalog architecture
* Product and variant CRUD with size, color, SKU, barcode, purchase price, selling price, and active/inactive status
* Product search/filtering and a frontend catalog page with separate Women’s and Men’s views
* Alembic migration `0004` with development departments and categories
* Variant-level inventory ledger with Opening Stock, Purchase, Sale, Sale Return, Purchase Return, Stock Adjustment In, and Stock Adjustment Out movements
* Ledger-derived current stock, negative-stock protection, low-stock thresholds, out-of-stock tracking, and inventory dashboard metrics
* Weighted Average Cost recalculation for inbound movements with two-decimal monetary rounding
* Protected Inventory page with Women’s/Men’s views, search/filter/pagination, movement history, and authorized manual movement posting
* Alembic migration `0005` for average cost, low-stock thresholds, and stock movements
* Supplier profiles with contact information, active status, duplicate validation, and protected management APIs
* Posted purchase records and purchase items preserving original quantities and unit costs
* Transaction-safe purchase posting that updates variant stock, recalculates WAC, and creates purchase-linked stock movements
* Purchase APIs and a Suppliers & Purchases page with purchase history and supplier filtering
* Alembic migration `0006` for suppliers, purchases, purchase items, and purchase traceability fields
* Customer profiles with name, optional phone/email/address/notes, active status, and role-protected CRUD APIs
* Customer search by name, phone, or email, paginated customer listing, detail endpoints, and a protected customer management page
* Seeded, protected Walk-in Customer foundation for future sales transactions
* Customer detail history foundations for sales, future invoices, and customer-linked purchase records
* Alembic migration `0007` for customers and the seeded walk-in customer
* Transaction-safe sales with customer or Walk-in selection, exact variant lines, selling prices, discounts, totals, and sale history/detail APIs
* Exact variant stock validation and reduction through sale-linked stock movements
* SaleItem Weighted Average Cost snapshots preserved for future COGS and gross-profit phases
* Protected Sales page with real customer, inventory, sales history, and sale-detail API integration
* Alembic migration `0008` for sales, SaleItems, WAC snapshots, and sale movement traceability
* Sale-linked invoices with one-to-one posted-sale enforcement and immutable invoice item snapshots
* Invoice number/date, customer, sale items, variant, quantity, unit price, discount, subtotal, total, and issued status
* Invoice history/detail APIs, authenticated printable PDF generation, and professional invoice UI
* Alembic migration `0009` for invoices and invoice items

* Invoice-linked payment records with Cash, Bank Transfer, Card, and Other methods
* Derived amount paid, remaining amount, and Unpaid/Partially Paid/Paid invoice status
* Transaction-safe payment posting, payment history APIs, and payment management UI
* Alembic migration `0010` for payment status, amount paid, and payment records
* Globally unique payment idempotency keys with conflict detection for safe retries
* Payment-ledger reconciliation before mutations, with signed append-only reversal records
* Reasoned payment reversal API and protected reversal controls in the invoice UI
* Alembic migration `0011` for payment reliability and reversal constraints
* Gross Profit report API with posted-sales revenue, WAC-snapshot COGS, gross profit, margin, daily/monthly grouping, and date filters
* Protected Gross Profit page with actual financial summaries and period detail
* Protected Reports & Analytics dashboard with Today, This week, This month, and Custom range filters
* Database-backed summaries and trends for sales revenue, purchases, payments, invoices, inventory, COGS, and gross profit
* Paginated Sales, Purchases, Inventory, Women's Inventory, Men's Inventory, Stock Movements, Customers, Suppliers, Invoices, and Payments reports
* Decision-useful revenue-versus-COGS trend chart and Women's/Men's inventory availability summaries
* Alembic migration `0012` adding date-filter indexes for customers, suppliers, and stock movements

What remains outside the current implementation is external production deployment, tenant isolation, server-side access-token revocation, and distributed application-level rate limiting. Phase 15 provides deployment assets and an operator runbook but does not perform an external deployment.

## Planned Features

Not yet implemented; listed for context.

* External production deployment with a selected host, domain, production secrets, TLS certificate, and off-host backup destination

## Development Phases

| Phase | Scope | Status |
| --- | --- | --- |
| 1 | Foundation & Project Architecture | Done |
| 2 | Authentication & Users | Done |
| 3 | Boutique / Business Setup | Done |
| 4 | Departments, Categories & Products | Done |
| 5 | Inventory | Done |
| 6 | Suppliers & Purchasing | Done |
| 7 | Customers | Done |
| 8 | Sales | Done |
| 9 | Invoicing & Billing | Done |
| 10 | Payments | Done |
| 11 | COGS & Gross Profit | Done |
| 12 | Reports & Analytics | Done |
| 13 | Audit Logs & Advanced Permissions | Done |
| 14 | Production Hardening | Done |
| 15 | Production Deployment | Prepared; not externally deployed |
| 16 | Quality Assurance & Reliability | Done |

## Technology Stack

**Backend:** Python 3.13+, FastAPI, SQLAlchemy 2.x, Pydantic v2 (+ pydantic-settings), Alembic, MySQL 8, PyMySQL, Pytest, HTTPX

**Frontend:** React 19, TypeScript, Vite, Tailwind CSS 4, Axios, React Router, TanStack Query

**Infrastructure:** Docker Compose (local MySQL only, for now), Git/GitHub

## Repository Layout

```text
clothing-boutique-management-system/
├── .env.example              # copy to .env (never commit .env)
├── docker-compose.yml        # local MySQL 8
├── docker/mysql/init/        # creates the test database on first container start
├── backend/
│   ├── alembic/              # migration environment + versions/
│   ├── app/
│   │   ├── api/              # deps.py + v1/ (router, endpoints/)
│   │   ├── core/             # config, logging, exceptions, error handlers, middleware
│   │   ├── db/               # Base + naming convention, engine/session
│   │   ├── models/           # ORM models (users, business profile, catalog, inventory)
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # business logic
│   │   └── main.py           # app factory
│   ├── tests/                # unit tests; tests/integration/ needs MySQL
│   ├── requirements.txt
│   └── requirements-dev.txt
└── frontend/
    └── src/
        ├── api/              # Axios client, error normalisation, endpoint functions
        ├── components/  config/  hooks/  layouts/  pages/  types/
        └── router.tsx, main.tsx
```

## Architecture Notes

* **Layering:** routes call services; services own business rules and the transaction boundary; models and the session live in `db/`. Repositories will be added only if a phase needs them.
* **Sessions and transactions:** one SQLAlchemy session per request (`get_db`). Services must call `commit()` explicitly; anything uncommitted is rolled back if a request fails.
* **Errors:** every error response has the same shape. Internal details (SQL, hostnames, stack traces) are logged with a request ID, never returned.

  ```json
  { "error": { "code": "not_found", "message": "Product not found.", "details": null }, "request_id": "..." }
  ```

* **Request IDs:** every response carries `X-Request-ID`, also shown in error bodies, so a user-reported error can be found in the logs.
* **CORS:** explicit origin allow-list from `CORS_ORIGINS`; wildcards are rejected at startup. Error responses (including 500s) still carry CORS headers so the browser shows the real error.
* **Time:** every database connection is set to UTC. Timestamp columns are stored as UTC.
* **Migrations:** all tables are created by Alembic migrations, never by hand. Constraint and index names follow a fixed naming convention so autogenerate output is stable on MySQL.
* **Config:** no secret has a default. The app refuses to start without `DB_PASSWORD`. API docs (`/docs`) are disabled when `APP_ENV=production`.

## Environment Variables

Defined in the root `.env` (see `.env.example`). Real environment variables override `.env`.

| Variable | Purpose | Default |
| --- | --- | --- |
| `APP_ENV` | `development`, `testing` or `production` | `development` |
| `DEBUG` | Must be `false` in production | `false` |
| `LOG_LEVEL` | Python log level | `INFO` |
| `JWT_SECRET` | Secret used to sign access tokens | **required** |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token lifetime | `30` |
| `CORS_ORIGINS` | Comma-separated allowed browser origins | `http://localhost:5173,http://127.0.0.1:5173` |
| `DB_HOST`, `DB_PORT` | MySQL address | `localhost`, `3306` |
| `DB_USER` | MySQL user | `boutique_user` |
| `DB_PASSWORD` | MySQL password | **required** |
| `DB_NAME` | Application database | `boutique_db` |
| `TEST_DB_NAME` | Database used only by integration tests (must differ from `DB_NAME`) | `boutique_test` |
| `DB_ROOT_PASSWORD` | Root password for the Docker MySQL container only | required by `docker-compose.yml` |

Frontend (`frontend/.env`, optional): `VITE_API_BASE_URL`, default `http://localhost:8000/api/v1`.

## Setup on Windows (PowerShell)

Prerequisites: Git, Python 3.13+, Node.js 20.19+ or 22.12+, and either Docker Desktop or a local MySQL 8 server.

### 1. Get the code and create `.env`

```powershell
git clone https://github.com/<your-account>/clothing-boutique-management-system.git
cd clothing-boutique-management-system
Copy-Item .env.example .env
notepad .env
```

Set real values for `DB_PASSWORD`, `DB_ROOT_PASSWORD`, and a long random `JWT_SECRET`. Never commit `.env`.

### 2. Start MySQL 8 (choose one)

**Option A - Docker (creates both databases and the user for you):**

```powershell
docker compose up -d db
docker compose ps
```

Wait until the `db` service shows `healthy`. The database, user and test database are created only on the first start of an empty volume. If you change the DB values in `.env` later, reset with `docker compose down -v` (this deletes the database data).

**Option B - local MySQL 8:** create the two empty databases and the user (tables come from Alembic, not from you):

```powershell
mysql -u root -p
```

```sql
CREATE DATABASE boutique_db   CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE boutique_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'boutique_user'@'localhost' IDENTIFIED BY 'the-same-password-as-DB_PASSWORD';
GRANT ALL PRIVILEGES ON boutique_db.*   TO 'boutique_user'@'localhost';
GRANT ALL PRIVILEGES ON boutique_test.* TO 'boutique_user'@'localhost';
FLUSH PRIVILEGES;
```

If the backend is refused with `localhost`, set `DB_HOST=127.0.0.1` in `.env`.

### 3. Backend

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

If PowerShell blocks `Activate.ps1`, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

Check it works:

* http://localhost:8000/api/v1/health - API is running (does not touch the database)
* http://localhost:8000/api/v1/health/db - MySQL connection check (`503` if MySQL is unreachable)
* http://localhost:8000/docs - interactive API docs (development only)

After applying the migration, create the first Owner exactly once through `POST /api/v1/auth/setup` (or the interactive API docs):

```json
{
  "email": "owner@example.com",
  "full_name": "Boutique Owner",
  "password": "use-a-long-unique-password"
}
```

Subsequent users are created by an Owner or Admin through the protected `/api/v1/users` endpoint. The frontend login page is available at http://localhost:5173/login.

### 4. Frontend (in a second terminal)

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The Dashboard and System status pages call the real health endpoints. The dev server uses port 5173 exactly (`strictPort`), because the backend CORS list expects it; if the port is taken, free it rather than changing it.

Build for production: `npm run build` (type-checks, then bundles into `frontend/dist`).

## Running Tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest                    # everything; MySQL integration tests are skipped if MySQL is unreachable
pytest -m "not mysql"     # unit tests only, no database needed
pytest -m mysql           # MySQL integration tests only
```

Read the summary line: skipped integration tests are listed with a reason and are **not** passes. Integration tests use `TEST_DB_NAME` and never touch `DB_NAME`.

What the suite covers: health endpoints, request IDs, the error format for every handled error type (including that internals are not leaked), CORS (allowed, blocked, and on 500 responses), settings validation, authentication and authorization flows, business-profile validation and permissions, catalog CRUD/search/filtering/variant validation and permissions, inventory movements/WAC/stock safeguards/low-stock filtering/dashboard metrics and permissions, and - against real MySQL 8 - connectivity, utf8mb4, UTC time zone, Alembic upgrade/downgrade, and the database health endpoint.

## Migrations

Run from `backend/`:

```powershell
alembic upgrade head                            # apply migrations
alembic current                                 # show current revision
alembic revision --autogenerate -m "describe change"   # after adding/changing models
alembic downgrade -1                            # roll back one revision
```

New model modules must be imported in `backend/app/models/__init__.py` so autogenerate can see them. Always review generated migrations before applying them.

## Known Limitations (through Phase 13)

* The frontend has no automated tests yet; it is verified by type-check, production build, and manual/scripted checks.
* Logout is stateless: the browser removes the short-lived access token; server-side token revocation and refresh-token rotation are outside Phase 2.
* Logo support currently stores a URL or storage path foundation; managed file upload and object-storage integration are planned for a later infrastructure phase.
* Audit request IDs are reserved in the audit schema but are not yet propagated through every mutation service.
* Tenant isolation is not implemented; deploy one boutique per isolated database.
* MySQL integration validation requires a reachable MySQL 8 staging database.
* Docker Compose defines only the MySQL service. Backend/frontend container images are planned for the deployment phase.
