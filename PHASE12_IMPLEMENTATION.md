# Phase 12 — Reports & Analytics

## Delivered scope

Phase 12 adds an authenticated reporting layer over the existing boutique data model. It does not duplicate sales, purchasing, inventory, invoice, payment, or financial tables. Reports query the existing source records and preserve the permanent WAC-based COGS design.

The protected dashboard is available at `/reports` and includes date presets for **Today**, **This week**, **This month**, and **Custom range**. The dashboard presents sales revenue, COGS, gross profit, gross margin, purchases, payments received, outstanding invoices, inventory units, and variant counts.

## Report coverage

The backend exposes `GET /api/v1/reports/overview` for summaries, revenue/COGS/gross-profit trends, and Women's/Men's inventory summaries. Paginated report endpoints are available at `GET /api/v1/reports/{report_name}` for:

- Sales
- Purchases
- Inventory
- Women's inventory
- Men's inventory
- Stock movements
- Customers
- Suppliers
- Invoices
- Payments

The report tables use `limit` and `offset` parameters with a maximum page size of 100. Date filtering is applied to the relevant business date: sale date, purchase date, stock movement timestamp, invoice date, payment date, or record creation date for master-data reports. Inventory reports show the current ledger-derived snapshot; they do not invent historical stock balances.

## Query design

The overview uses database-side `COUNT` and `SUM` aggregates. Revenue and COGS remain separated to avoid multiplying multi-line sale revenue. COGS continues to use SaleItem WAC snapshots. Inventory summaries use the traceable stock movement ledger and join through the shared department/category/product/variant architecture. Existing indexes on business dates, statuses, foreign keys, and stock movement references support the report paths. Alembic migration `0012` adds direct `created_at` indexes for customers, suppliers, and stock movements so their date-filtered reports do not require a full table scan.

The dashboard includes one decision-useful chart: a compact revenue-versus-COGS trend with gross-profit summary cards. It avoids decorative charts that would not improve operational decisions. Department cards show units, variants, low-stock variants, and out-of-stock variants to support replenishment decisions.

## Verification

The Phase 12 report API tests cover financial summary calculations, department inventory, all date presets, custom-range validation, authentication, all report categories, pagination, and empty-page behavior. The Phase 12 test module passed with `3 passed, 2 warnings`. The complete backend suite passed with `84 passed, 5 skipped, 2 warnings`; the five MySQL integration tests were skipped because no MySQL server was reachable. Frontend TypeScript/Vite production build and Python compilation passed.

Migration `0012` adds the report indexes. No Expenses or operating-expense report was created. Phase 12 is complete; later work belongs to Phase 13.
