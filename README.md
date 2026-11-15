<div align="center">

# 🧵 Luxe Threads — Boutique Management System

### A modern Point of Sale (POS), Inventory Ledger & Retail Management Suite for Apparel Boutiques.

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React 19](https://img.shields.io/badge/React_19-61DAFB?style=flat-square&logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript_5-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![Tailwind CSS v4](https://img.shields.io/badge/Tailwind_CSS_v4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![MySQL 8](https://img.shields.io/badge/MySQL_8.0-4479A1?style=flat-square&logo=mysql&logoColor=white)](https://www.mysql.com)
[![Python 3.13](https://img.shields.io/badge/Python_3.13-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-emerald.svg?style=flat-square)](LICENSE)

[Features](#-key-features) • [Tech Stack](#-tech-stack) • [Quick Start](#-quick-start) • [Credentials](#-default-credentials) • [Testing](#-testing--quality)

</div>

---

## 📌 Overview

**Luxe Threads** is an end-to-end management platform engineered specifically for clothing boutiques and apparel retailers. Built to bridge front-of-house checkout speed with back-of-house accounting accuracy, it provides automated **Weighted Average Cost (WAC)** valuation, immutable inventory movement auditing, multi-variant sizing matrices, and seamless thermal receipt settlement.

The interface is crafted in a **Modern Luxury Boutique** aesthetic — pairing Deep Emerald accents (`#064e3b`) and Warm Alabaster canvas (`#f8f7f4`) with subtle champagne brass touches for an executive, clutter-free experience.

---

## ✨ Key Features

### 🛒 Point of Sale (POS) Counter
* **Barcode Scanner Integration**: Instantly register items with physical USB/Bluetooth barcode readers or live SKU search.
* **Smart Customer Allocation**: Select registered clients or transact directly with counter Walk-in customers.
* **Flexible Payments**: Supports Cash, Card, and Bank Transfer with automated cash-tendered change computation.
* **Thermal Receipts**: Generates crisp, standardized 80mm receipts with one-click browser print integration.

### 👗 Multi-Variant Apparel Catalog
* **Dual Department Architecture**: Dedicated Women's and Men's departmental views built on a unified catalog database.
* **Size & Color Matrices**: Track multiple SKUs, sizes, colors, purchase prices, and selling prices under each parent item.
* **Barcode Label Generation**: Built-in barcode generator and printable price tag labels.

### 📦 Inventory Ledger & WAC Costing
* **Double-Entry Style Ledger**: Every single stock delta is recorded as an immutable ledger movement (`Purchase`, `Sale`, `Return`, `Adjustment`).
* **Zero Negative Stock**: Database-level locks prevent selling or adjusting below physical inventory quantities.
* **Automated WAC Valuation**: Weighted Average Cost is calculated on inbound supplier shipments and snapshotted per sale item for exact COGS & gross margin accuracy.
* **Stock Alert Monitor**: Highlights variants at or beneath defined low-stock reorder thresholds.

### 💳 Invoicing & Payment Reliability
* **Sequential Invoicing**: Auto-numbers sales invoices with immutable line item snapshots.
* **Idempotency Keys**: Guarantees network retries cannot accidentally double-charge customers.
* **Payment Reversals**: Authorized staff can reverse payments with reason logging and ledger tracking.

### 🔄 Returns & Operating Expenses
* **Customer Returns**: Process returns with optional automatic restocking into inventory.
* **Operating Expense Tracker**: Categorize daily operating outflows (rent, utilities, packaging, marketing) for complete financial health tracking.

### 🛡️ Enterprise Security (RBAC)
* **Granular Permissions**: Role-Based Access Control (`Owner`, `Admin`, `Manager`, `Staff`).
* **Argon2 Hashing**: Industry-standard Argon2 password hashing.
* **Stateless JWT**: Short-lived JSON Web Tokens with strict cryptographic signature verification.

---

## 🛠️ Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend API** | FastAPI, Python 3.13, Pydantic v2, PyJWT |
| **ORM & Migrations** | SQLAlchemy 2.0 (Strict Types), Alembic, PyMySQL |
| **Database** | MySQL 8.0 (InnoDB, utf8mb4 encoding, strict UTC timestamps) |
| **Frontend SPA** | React 19, TypeScript 5.7, Vite 8 |
| **Styling** | Tailwind CSS v4, Plus Jakarta Sans, JetBrains Mono |
| **Data Fetching** | TanStack React Query v5, Axios |
| **DevOps / Containers** | Docker, Docker Compose, Nginx |

---

## ⚡ Quick Start

### 1. Prerequisites
Ensure you have **Python 3.13+**, **Node.js 20+**, and **MySQL 8.0** (or Docker).

### 2. Clone & Environment Setup
```bash
git clone https://github.com/muhammad-amin-ai/clothing-boutique-management-system.git
cd clothing-boutique-management-system
cp .env.example .env
```

### 3. Spin Up Database

**Via Docker (Fastest):**
```bash
docker compose up -d db
```

**Via Local MySQL:**
```sql
CREATE DATABASE boutique_db   CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE boutique_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'boutique_user'@'localhost' IDENTIFIED BY 'amin12345';
GRANT ALL PRIVILEGES ON boutique_db.* TO 'boutique_user'@'localhost';
GRANT ALL PRIVILEGES ON boutique_test.* TO 'boutique_user'@'localhost';
FLUSH PRIVILEGES;
```

### 4. Start Backend API
```bash
cd backend
python -m venv .venv

# Windows:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
* API Health Check: `http://127.0.0.1:8000/api/v1/health`
* Interactive API Documentation: `http://127.0.0.1:8000/docs`

### 5. Start Frontend App
```bash
# In a separate terminal:
cd frontend
npm install
npm run dev
```
Open **`http://127.0.0.1:5173`** in your browser.

---

## 🔑 Default Credentials

For local development and testing, a seeded owner profile is available:

| Attribute | Value |
| :--- | :--- |
| **Email** | `test@example.com` |
| **Password** | `test12345` |
| **Role** | `Owner` (Full access) |

*(A **"Fill Credentials"** shortcut is also present on the login card for one-click testing.)*

---

## 🧪 Testing & Quality

Run the full integration test suite against the live MySQL test database:

```bash
# Backend test suite (120 test cases)
cd backend
pytest -v

# Frontend type check & production build
cd frontend
npm run build
```

---

## 📂 Repository Layout

```text
clothing-boutique-management-system/
├── backend/
│   ├── alembic/              # Database migration versions (0001 → 0014)
│   ├── app/
│   │   ├── api/v1/           # REST endpoints (auth, catalog, inventory, pos, reports)
│   │   ├── core/             # Security, JWT tokens, config, exception handlers
│   │   ├── db/               # Database engine & session lifecycle
│   │   ├── models/           # SQLAlchemy Declarative models
│   │   ├── schemas/          # Pydantic input/output validation
│   │   └── services/         # Core business logic (WAC, inventory, payment ledger)
│   └── tests/                # Automated integration & unit test suite
├── frontend/
│   ├── src/
│   │   ├── api/              # Axios service endpoints
│   │   ├── components/       # POS Thermal Receipt, Sidebar, Barcode, Status Badges
│   │   ├── pages/            # POS Counter, Catalog, Inventory Ledger, Analytics
│   │   └── index.css         # Modern Luxury theme tokens & styles
│   ├── package.json
│   └── vite.config.ts
├── deploy/                   # Production Dockerfiles, backup scripts & Nginx configs
├── docker-compose.yml        # Development MySQL 8 container configuration
└── README.md
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
