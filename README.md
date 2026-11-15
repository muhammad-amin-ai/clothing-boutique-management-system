# Boutique Management System

A web-based retail management and Point of Sale (POS) platform built specifically for clothing boutiques. The application handles counter checkout, inventory tracking with Weighted Average Cost (WAC) valuation, multi-variant apparel catalogs, supplier purchasing, invoicing, payments, customer management, and financial reporting.

---

## Features

### 1. Point of Sale (POS) Counter
* **Barcode Scanner Support**: Quickly add items to cart via USB/Bluetooth barcode scanner or SKU entry.
* **Customer Selection**: Tag sales to registered customers or default to walk-in counter clients.
* **Payment Settlement**: Supports Cash, Credit/Debit Card, and Bank Transfer with automated cash-tendered change calculation.
* **Thermal Receipts**: Generates clean 80mm receipts with instant browser print integration.

### 2. Catalog & Apparel Variants
* **Structured Hierarchy**: Department (Women's / Men's) → Category → Product → Variants.
* **Variant Tracking**: Manage distinct sizes, colors, barcodes, purchase prices, and selling prices under a single parent product.
* **Barcode Label Generator**: Built-in price tag preview and label printing.

### 3. Inventory Ledger & Costing
* **Strict Audit Ledger**: Every stock change is recorded as an immutable movement (Opening Stock, Purchase, Sale, Return, or Adjustment).
* **Negative Stock Prevention**: Transactions are verified at the database level to ensure variants cannot fall below zero.
* **Weighted Average Cost (WAC)**: Automatically recalculates unit costs upon receiving supplier inventory and snapshots cost on every sale item for precise Gross Margin and COGS calculation.
* **Reorder Alerts**: Flags variants at or below defined low-stock thresholds.

### 4. Purchasing & Suppliers
* Manage vendor profiles, purchase orders, and stock receipts.
* Auto-updates on-hand inventory and recalculates inventory valuations upon receiving orders.

### 5. Invoicing & Payment Reconciliation
* Generates unique sequential invoices for counter and customer sales.
* Tracks partial payments, paid-in-full statuses, and remaining balances.
* **Payment Idempotency**: Prevents accidental duplicate charges on retried requests.
* **Payment Reversals**: Allows authorized staff to issue reasoned payment reversals with audit tracking.

### 6. Returns & Operating Expenses
* Process customer returns with optional restocking to inventory.
* Record day-to-day operating expenses (utilities, rent, packaging, marketing) for clear operational accounting.

### 7. User Roles & Security
* Multi-tier role permissions: `Owner`, `Admin`, `Manager`, and `Staff`.
* Passwords secured using Argon2 password hashing.
* Stateless JSON Web Token (JWT) bearer authentication with automatic expiration.

---

## Tech Stack

* **Backend**: Python 3.13, FastAPI, SQLAlchemy 2.0, Alembic, PyMySQL
* **Database**: MySQL 8.0 (InnoDB engine, utf8mb4 encoding, strict UTC timezone)
* **Frontend**: React 19, TypeScript, Vite, Tailwind CSS v4, TanStack React Query
* **Icons & UI**: Custom SVG icon system, responsive sidebar layout, luxury-inspired color palette

---

## Local Setup

### Prerequisites
* Python 3.13+
* Node.js 20+ and npm
* MySQL 8.0 (running locally or via Docker)

### 1. Database Setup

Using Docker:
```bash
docker compose up -d db
```

Or on local MySQL:
```sql
CREATE DATABASE boutique_db   CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE boutique_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'boutique_user'@'localhost' IDENTIFIED BY 'amin12345';
GRANT ALL PRIVILEGES ON boutique_db.* TO 'boutique_user'@'localhost';
GRANT ALL PRIVILEGES ON boutique_test.* TO 'boutique_user'@'localhost';
FLUSH PRIVILEGES;
```

### 2. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create and activate virtual environment
python -m venv .venv

# Windows
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements-dev.txt

# Run migrations
alembic upgrade head

# Start API server
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

The API will be available at `http://127.0.0.1:8000`  
Interactive Swagger docs: `http://127.0.0.1:8000/docs`

### 3. Frontend Setup

In a new terminal:

```bash
# Navigate to frontend directory
cd frontend

# Install packages
npm install

# Start Vite dev server
npm run dev
```

Open `http://127.0.0.1:5173` in your browser.

---

## Default Login Credentials

A default owner account is pre-configured for local evaluation:

* **Email**: `test@example.com`
* **Password**: `test12345`
* **Role**: `Owner` (Full system access)

*(You can also click the "Fill Credentials" button on the sign-in page to auto-populate the fields.)*

---

## Running Tests

### Backend Unit & Integration Tests
```bash
cd backend
pytest -v
```

### Frontend Build & Type Check
```bash
cd frontend
npm run build
```

---

## Project Structure

```text
├── backend/
│   ├── alembic/              # Database schema migrations
│   ├── app/
│   │   ├── api/v1/           # API routes (auth, catalog, inventory, pos, sales, reports)
│   │   ├── core/             # Security, JWT tokens, config, exception handling
│   │   ├── db/               # Database engine and session setup
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic validation schemas
│   │   └── services/         # Business logic (inventory ledger, WAC calculation)
│   └── tests/                # Test suite
├── frontend/
│   ├── src/
│   │   ├── api/              # Axios API clients
│   │   ├── components/       # Reusable UI components (POS receipt, sidebar, badges)
│   │   ├── pages/            # View pages (POS, Dashboard, Inventory, Catalog, Invoices)
│   │   └── index.css         # Theme tokens and Tailwind CSS styles
│   ├── package.json
│   └── vite.config.ts
├── deploy/                   # Production Dockerfiles and deployment configs
├── docker-compose.yml        # Development MySQL container
└── README.md
```

---

## License

This project is licensed under the MIT License.
