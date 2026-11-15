# Phase 11 Production MySQL Schema and Query Review

## Accounting correctness

COGS remains based on the immutable `sale_items.cost_snapshot` captured at sale posting. The optimized report calculates `quantity × cost_snapshot` and never reads the current product variant average cost for historical sales. Revenue uses posted `sales.total_amount`; voided sales are excluded. Gross profit remains revenue minus COGS.

## Query optimization

The previous implementation loaded every posted Sale and SaleItem into Python. It was correct for small data sets but would consume unnecessary application memory and increase response latency as sales history grows.

The service now uses two database-side aggregate queries:

1. A sale-level revenue query grouped by `DATE(sales.sale_date)`, counting sales and summing `sales.total_amount`.
2. A separate SaleItem COGS query joined to sales, grouped by the same day, summing `sale_items.quantity` and `sale_items.quantity * sale_items.cost_snapshot`.

The queries are intentionally separate. Joining revenue and SaleItems in one aggregate would multiply a multi-line sale's `total_amount` once per line and overstate revenue. A regression test now proves multi-line revenue is not multiplied.

Daily and monthly grouping is performed from the compact daily aggregate result in Python. Date filters remain sargable range predicates on `sales.sale_date`; `DATE(sales.sale_date)` is used only for grouping.

## Schema and indexes

No new schema or migration is required for Phase 11 because the existing schema already preserves the required accounting source data. Relevant production indexes are present:

- `sales(status, sale_date)` supports posted-sale date filtering.
- `sales(sale_date)` supports date ordering/filtering paths.
- `sale_items(sale_id)` supports the COGS join.
- `sale_items(variant_id)` supports existing sale-item lookups.

The existing `sale_items.cost_snapshot` is `NUMERIC(12,2) NOT NULL`, and quantity is an integer. Payment tables are not joined into the COGS query, correctly keeping payment settlement separate from earned sales revenue and inventory cost.

## Verification

The generated SQL was rendered for the MySQL dialect and uses valid `DATE`, `COUNT`, `SUM`, and inner-join expressions. The multi-line aggregation test, financial report tests, and end-to-end purchase-to-profit test passed. The complete backend suite passed with `81 passed, 5 skipped, 2 warnings`; the five MySQL integration tests were skipped because no MySQL server was reachable. The frontend production build and Python compilation passed.

A live MySQL `EXPLAIN` and concurrent InnoDB execution plan could not be run in this environment. The query design is production-oriented and index-compatible, but final optimizer statistics and lock behavior should be checked against the deployed MySQL 8 dataset before release.
