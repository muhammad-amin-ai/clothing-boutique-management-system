# Luxe Threads Boutique Management System

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19.0-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4.0-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![MySQL 8](https://img.shields.io/badge/MySQL-8.0_InnoDB-4479A1?style=for-the-badge&logo=mysql&logoColor=white)](https://www.mysql.com)
[![Python](https://img.shields.io/badge/Python-3.13+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![Tests](https://img.shields.io/badge/Test_Suite-120_Passed-success?style=for-the-badge&logo=pytest&logoColor=white)](#testing)

A production-grade, web-based boutique management platform engineered for apparel retail. Designed with strict transactional consistency, immutable inventory ledger tracking, Weighted Average Cost (WAC) valuation, and a modern luxury design palette.

---

## 🌟 Key Highlights & Capabilities

* **Modern Luxury Boutique UI**: Refined Deep Emerald (`#064e3b`), Warm Alabaster Canvas, and Champagne Brass accents styled with Tailwind CSS v4, custom segmented controls, and fluid tab transitions.
* **Point of Sale (POS) Counter**: Rapid barcode scanner integration, instant customer allocation, payment method toggles (Cash, Card, Bank Transfer), cash-tendered change calculator, and 80mm thermal receipt generation with browser print triggers.
* **Weighted Average Cost (WAC) Engine**: Strict 2-decimal rounded costing recalculated automatically on inbound movements; snapshot preserved on each sale item for exact COGS and gross margin reporting.
* **Shared Department Architecture**: Separate Women's and Men's departmental inventory management while sharing the underlying product, category, and variant data structures.
* **Inventory Ledger Auditing**: Immutable stock movements (Opening Stock, Purchases, Sales, Sale Returns, Purchase Returns, and Adjustments) preventing negative inventory states.
* **Enterprise Invoicing & Payments**: 1-to-1 posted sales billing, UUID-based idempotency keys preventing double-charging, payment reconciliation, and signed append-only reversal trails.
* **Operating Expenses & Returns**: Operational outflow tracking and full sale-return stock restorations.
* **Multi-Role Security (RBAC)**: Role hierarchy (`Owner`, `Admin`, `Manager`, `Staff`) enforced at API dependency level, with Argon2 password hashing and stateless JWT bearer authentication.

---

## 🏢 Business Process Workflow

```mermaid
flowchart LR
    A["Supplier"] --> B["Purchase Order"]
    B --> C["Stock Ledger (WAC Calc)"]
    C --> D["Inventory Catalog"]
    D --> E["POS / Counter Sale"]
    E --> F["Sales Invoice"]
    F --> G["Payment Settlement"]
    G --> H["COGS & Gross Profit"]
    H --> I["Audit & Analytics"]
```

---

## 🔐 Default Development Credentials

For immediate evaluation and local testing:

| Field | Value | Notes |
| :--- | :--- | :--- |
| **Email** | `test@example.com` | Configured with **Owner** privileges |
| **Password** | `test12345` | Hashed with Argon2 |
| **Auto-Fill** | One-Click Button | Available directly on the `/login` screen |

---

## 🛠️ Tech Stack & Architecture

### Backend
* **Framework**: FastAPI (Python 3.13+)
* **Database**: MySQL 8 (InnoDB Engine with utf8mb4 collation and strict UTC timezone)
* **ORM & Migrations**: SQLAlchemy 2.x + Alembic (14 sequential migrations)
* **Authentication**: Argon2 (`argon2-cffi`) + JSON Web Tokens (PyJWT)
* **Testing**: Pytest, HTTPX, PyMySQL

### Frontend
* **Framework**: React 19 + TypeScript
* **Tooling**: Vite 8 + PostCSS
* **Styling**: Tailwind CSS v4 with custom tokens and typography (`Plus Jakarta Sans` & `JetBrains Mono`)
* **State & Networking**: TanStack React Query v5 + Axios client
* **Icons & UI**: Custom SVG icon system, segmented controls, receipt generator

---

## 🚀 Quick Start Guide

### 1. Clone & Configure Environment

```powershell
git clone https://github.com/muhammad-amin-ai/clothing-boutique-management-system.git
cd clothing-boutique-management-system
Copy-Item .env.example .env
```

Verify your database connection parameters in `.env`:
```ini
DB_HOST=localhost
DB_PORT=3306
DB_USER=boutique_user
DB_PASSWORD=amin12345
DB_NAME=boutique_db
TEST_DB_NAME=boutique_test
JWT_SECRET=replace-with-a-long-random-secret
```

### 2. Database Initialization (MySQL 8)

**Option A — Docker Compose (Recommended)**:
```powershell
docker compose up -d db
```

**Option B — Local MySQL**:
```sql
CREATE DATABASE boutique_db   CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE boutique_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'boutique_user'@'localhost' IDENTIFIED BY 'amin12345';
GRANT ALL PRIVILEGES ON boutique_db.* TO 'boutique_user'@'localhost';
GRANT ALL PRIVILEGES ON boutique_test.* TO 'boutique_user'@'localhost';
FLUSH PRIVILEGES;
```

### 3. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# Apply all database migrations (up to 0014)
alembic upgrade head

# Start FastAPI development server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

* Backend Health Check: [http://127.0.0.1:8000/api/v1/health](http://127.0.0.1:8000/api/v1/health)
* Interactive Swagger Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 4. Frontend Setup

In a new terminal:

```powershell
cd frontend
npm install
npm run dev
```

* Frontend Application: [http://127.0.0.1:5173](http://127.0.0.1:5173)

---

## 🧪 Testing & Verification

The system includes a comprehensive integration and unit test suite verifying business logic, role matrices, financial formulas, and MySQL locking.

```powershell
# Run the complete test suite against MySQL
cd backend
pytest -v
```

**Verification Results:**
* **Backend Tests**: `120 passed, 0 failed, 1 skipped` (Windows bash syntax check skipped).
* **Frontend Build**: `tsc -b && vite build` compiles with `0 errors`.
* **Security Audit**: `npm audit` reports `0 vulnerabilities`.

---

## 📁 Repository Structure

```text
├── backend/
│   ├── alembic/              # 14 Schema migrations (Users -> Inventory -> Payments -> Expenses)
│   ├── app/
│   │   ├── api/v1/           # REST endpoints (auth, catalog, inventory, pos, sales, invoices, etc.)
│   │   ├── core/             # Security, JWT, middleware, exception handlers, config
│   │   ├── db/               # SQLAlchemy session & base models
│   │   ├── models/           # Declarative models (Product, Variant, Movement, Invoice, etc.)
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   └── services/         # Business services (WAC calculation, payment idempotency)
│   └── tests/                # Unit and integration test suite
├── frontend/
│   ├── src/
│   │   ├── api/              # Axios API service bindings
│   │   ├── components/       # ThermalReceipt, Sidebar, PageHeader, Barcode, etc.
│   │   ├── config/           # Navigation and route definitions
│   │   ├── pages/            # POS, Dashboard, Catalog, Inventory, Reports, Invoices, Expenses
│   │   └── index.css         # Modern Luxury theme tokens & Tailwind v4 layers
├── deploy/                   # Dockerfiles, Nginx edge configs, and production scripts
├── docker-compose.yml        # MySQL 8 development service container
└── README.md                 # Project documentation
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
