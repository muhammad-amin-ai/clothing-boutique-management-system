# Migration 0011 Rollback and Concurrency Review

## Migration review

Migration `0011_payment_reliability` upgrades revision `0010` by replacing the positive-payment check with a nonzero signed-payment check, adding idempotency keys, adding reversal flags and links, backfilling deterministic keys for legacy payment rows, and creating unique/foreign-key constraints.

The downgrade reverses those schema changes in dependency order: it removes the self-referential foreign key, reversal and idempotency uniqueness constraints, reversal columns, idempotency keys, and the nonzero check, then recreates the original positive-payment check.

A rollback-safety guard was added before any downgrade operation. Migration `0011` refuses to downgrade when reversal rows or negative payments exist because revision `0010` cannot represent signed reversal entries. Migration `0010` also refuses to drop the payment table or invoice payment columns while payment rows or nonzero invoice aggregates exist. This prevents a normal Alembic rollback from silently deleting financial ledger data. The guard fails before schema changes begin.

A rollback still requires an explicit data-export/archive decision for any non-empty payment ledger. That is intentional: a downgrade that silently deletes financial records would not be safe.

## Manual concurrency test

A reusable two-thread harness was run against an isolated file-backed SQLite database using two independent SQLAlchemy sessions and the real FastAPI payment endpoint. Both threads submitted the same invoice payment simultaneously with the same idempotency key, amount, method, date, reference, and notes.

Observed result after the retry refinement:

| Check | Result |
| --- | --- |
| Thread 1 response | HTTP 201 Created |
| Thread 2 response | HTTP 201 Created, idempotent existing-result response |
| Payment rows persisted | Exactly 1 |
| Persisted payment amount | `100.00` |
| Invoice `amount_paid` | `100.00` |
| Duplicate payment created | No |

The two successful responses referenced the same payment row and returned the same invoice aggregate. The test initially exposed a stale-snapshot race in SQLite that returned a misleading ledger-inconsistency conflict for the retry; the service now rechecks the idempotency key after a reconciliation conflict and returns the committed result safely.

## Limitation

SQLite does not implement MySQL/InnoDB row-lock semantics for `SELECT ... FOR UPDATE`. The manual test proves the database uniqueness constraint, service retry behavior, and no-duplicate invariant in the local harness, but it does not certify concurrent lock ordering or wait behavior in MySQL. A real MySQL 8 two-session test remains required before production deployment. The full backend suite still reports `76 passed, 5 skipped`; the five skipped tests are the unreachable MySQL integration tests.
