# Phase 11 Financial Pipeline Integration Review

## Scope

The end-to-end test covers the complete financial path using real API endpoints and database-backed application sessions:

```text
Purchase → Inventory/WAC → Sale → Invoice → Payments → COGS/Gross Profit
```

The scenario receives 10 units at PKR 300 each, sells 2 units at PKR 500 each, creates the linked invoice, records two payments, and requests the gross-profit report for the sale date.

## Verified result

| Pipeline stage | Verified result |
| --- | --- |
| Purchase | 10 units received at PKR 300.00 |
| Inventory | Stock became 10; WAC became PKR 300.00 |
| Sale | 2 units sold at PKR 500.00 each |
| Sale cost snapshot | PKR 300.00 per unit |
| Inventory after sale | Stock became 8 |
| Sales revenue | PKR 1,000.00 |
| Invoice | Linked total PKR 1,000.00 |
| First payment | PKR 400.00 cash; invoice partially paid |
| Second payment | PKR 600.00 bank transfer; invoice fully paid |
| Payment history | Exactly two payment records |
| COGS | 2 × PKR 300.00 = PKR 600.00 |
| Gross profit | PKR 1,000.00 − PKR 600.00 = PKR 400.00 |
| Gross margin | 40.00% |

The report confirms that payment completion does not change revenue, COGS, or gross profit. COGS is derived from the immutable SaleItem WAC snapshot rather than the current variant average cost.

## Test execution

The new end-to-end integration test passed:

```text
1 passed, 2 warnings
```

The focused financial set passed:

```text
12 passed, 2 warnings
```

The complete backend regression suite passed:

```text
80 passed, 5 skipped, 2 warnings
```

The MySQL-marked integration suite was run explicitly:

```text
5 skipped, 80 deselected, 2 warnings
```

All five MySQL tests were skipped because the configured MySQL test database was unreachable. Therefore, SQLite/API integration behavior is verified, but MySQL 8 migration behavior, MySQL check constraints, and InnoDB locking were not executed in this environment.

The frontend production build passed with TypeScript checking and Vite bundling. Python compilation passed for all backend source and test files.

## Files added or updated

The end-to-end test is located at `backend/tests/test_financial_pipeline_integration.py`. It uses the real purchase, inventory, sales, invoice, payment, and financial-report APIs. No Expenses or operating-expense behavior was introduced.
