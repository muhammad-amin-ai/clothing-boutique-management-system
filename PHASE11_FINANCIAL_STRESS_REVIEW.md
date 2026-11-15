# Phase 11 Concurrent Financial Stress Review

## Test design

The reusable harness `backend/tools/mock_financial_stress.py` uses a file-backed SQLite database and the real FastAPI endpoints. It creates five manager users, five invoices, and five payment workers per invoice. Each invoice has five concurrent PKR 200 payment submissions, for 25 payment writers total. Ten additional workers concurrently query the daily gross-profit report. Each request uses an independent `TestClient` and database session.

The test starts all 35 workers behind a barrier and records HTTP status, elapsed time, error messages, persisted payment rows, invoice aggregates, and final COGS/gross-profit values.

## Results

Three repeated runs completed as follows:

| Run | Workers completed | Payment responses | Report responses | Payment rows | Payment total | Wall time | Deadlock/lock exception |
| --- | ---: | --- | --- | ---: | ---: | ---: | --- |
| 1 | 35/35 | 18 × 201, 7 × 409 | 10 × 200 | 18 | PKR 3,600.00 | 548 ms | None |
| 2 | 35/35 | 17 × 201, 8 × 409 | 10 × 200 | 17 | PKR 3,400.00 | 608 ms | None |
| 3 | 35/35 | 17 × 201, 8 × 409 | 10 × 200 | 17 | PKR 3,400.00 | 651 ms | None |

No `deadlock`, `lock wait timeout`, `database is locked`, `OperationalError`, timeout, traceback, or unhandled exception appeared in the stress logs. The 409 responses were application conflicts with the message `Invoice payment ledger is inconsistent; reconcile it before recording another payment.`

The final report query returned HTTP 200 in every run. Its stable final values were:

```text
Sales revenue: PKR 5,000.00
COGS: PKR 3,000.00
Gross profit: PKR 2,000.00
Gross margin: 40.00%
```

Those values are based on five posted sales of two units each at PKR 500 revenue per unit and PKR 300 WAC cost per unit. Payment activity does not alter the COGS calculation.

## Finding

The mock test reproducibly exposes a SQLite limitation, not a safe production concurrency result. SQLite does not implement the MySQL/InnoDB row-lock semantics requested by `SELECT ... FOR UPDATE`. Concurrent writers therefore read stale invoice aggregates. Some submissions are rejected by the reconciliation guard and invoice `amount_paid` remains stale at PKR 200.00 even when multiple payment ledger rows exist. The persisted ledger rows themselves are not duplicated, and the final financial report remains correct because it reads posted sales and immutable SaleItem cost snapshots rather than invoice payment aggregates.

This is a useful failure-mode result: the reconciliation guard prevents silent acceptance of inconsistent subsequent payments, but the local SQLite mock cannot prove correct serialization of concurrent payment updates.

## Conclusion and required production verification

The stress run found no deadlocks or database lock exceptions in the mock environment and verified that concurrent COGS queries remain responsive and financially stable. It did **not** certify concurrent payment correctness. A real MySQL 8/InnoDB stress run is still required to verify that invoice row locks serialize the five same-invoice payment writers, all 25 valid payments commit, each invoice reaches PKR 1,000.00 paid, and no payment is incorrectly rejected due to a stale snapshot.
