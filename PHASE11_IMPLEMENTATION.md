# Phase 11 — COGS & Gross Profit

## Accounting architecture

Phase 11 uses the permanent Weighted Average Cost decision. No FIFO or LIFO logic was introduced. The existing `SaleItem.cost_snapshot` is the immutable unit-cost source captured when each sale is posted from the variant's then-current WAC.

For each posted sale item:

```text
COGS = quantity sold × immutable SaleItem cost_snapshot
```

For each posted sale:

```text
Sales Revenue = Sale.total_amount
Gross Profit = Sales Revenue − COGS
Gross Margin % = Gross Profit ÷ Sales Revenue × 100
```

Sales revenue is the actual net sale total after line discounts. Voided sales are excluded. Current product-variant average cost is never used to recalculate historical COGS.

## Backend API

`GET /api/v1/financial-reports/gross-profit` is authenticated and supports:

- `start_date` — optional inclusive date filter
- `end_date` — optional inclusive date filter
- `group_by=day|month` — period grouping, defaulting to day

The response contains total sales count, units sold, sales revenue, COGS, gross profit, gross margin percentage, and period-level detail. Empty date ranges return zero-safe financial values. Invalid date ranges are rejected.

The service reads posted sales and SaleItems using SQLAlchemy and performs Decimal-based PKR rounding to two places. No manually entered profit value or Expenses/Operating Expenses concept exists.

## Frontend

The protected `/reports/gross-profit` page provides date filters, daily/monthly grouping, summary cards, gross margin, period detail, and an explicit explanation that COGS comes from immutable WAC sale snapshots. It uses the real API and displays no operating-expense or net-profit calculations.

## Verification

The report service uses separate database-side revenue and SaleItem COGS aggregates to avoid loading all history into Python and to prevent multi-line revenue multiplication. The backend suite passed with `81 passed, 5 skipped, 2 warnings`. In addition to the unit/API financial tests, an end-to-end purchase → inventory/WAC → sale → invoice → payments → report test verifies PKR 1,000.00 revenue, PKR 600.00 COGS, PKR 400.00 gross profit, 40.00% margin, and a fully paid invoice. The financial tests also verify historical WAC snapshots after later purchases, multi-line revenue aggregation, daily and monthly grouping, inclusive date filtering, invalid ranges, authentication, and empty reports. Python compilation passed. The frontend TypeScript/Vite production build passed; Vite emitted only an existing large-chunk advisory. MySQL integration tests were skipped because no MySQL server was available in the execution environment.
