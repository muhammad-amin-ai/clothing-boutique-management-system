# Phase 10 — Payments and Payment Reliability

## Scope completed

Phase 10 adds payment management connected to the existing sale-linked invoice system. It does not implement COGS, gross-profit reporting, reports, Expenses, or operating-expense calculations.

Payments support `cash`, `bank_transfer`, `card`, and `other` methods. Invoice payment status is `unpaid`, `partially_paid`, or `paid`.

## Backend changes

Migration `0010` introduced invoice payment totals and the initial payment ledger. Migration `0011` adds a globally unique idempotency key, signed payment amounts, linked reversal records, and reversal constraints. Existing payment rows are assigned deterministic legacy idempotency keys during migration.

`POST /api/v1/invoices/{invoice_id}/payments` requires an idempotency key. The service locks the invoice, reconciles the stored invoice aggregate against the signed payment ledger, checks the idempotency key, rejects voided invoices and overpayments, updates the invoice aggregate/status, inserts the payment row, and commits once. Repeating the same request with the same key returns the existing result without creating a duplicate. Reusing a key with a different payload returns a conflict.

`POST /api/v1/invoices/{invoice_id}/payments/{payment_id}/reverse` creates an auditable negative payment entry linked to the original payment. Reversals require a reason and idempotency key, are restricted to Owners/Admins/Managers, cannot be repeated for the same original payment, and update the invoice aggregate/status transactionally. Reversal retries with the same key are idempotent.

`remaining_amount` is derived as `total_amount - amount_paid` and is never accepted as user input or stored as an independent source of truth. Before either payment posting or reversal, the service compares the invoice aggregate to `SUM(payments.amount)` and refuses to mutate an inconsistent ledger until it is reconciled.

## Frontend changes

The protected Invoices & Billing page now displays signed payment history, reversal markers, and a manager-authorized Reverse action that requires a reason. Payment submissions generate a unique idempotency key automatically, protecting normal browser retries. The page continues to show payment status, total, paid amount, remaining amount, and backend validation errors.

## Verification

The backend suite passed with `76 passed, 5 skipped`; the five skips are MySQL integration tests because MySQL was unavailable in the execution environment. The payment tests cover partial/full payment, all supported methods, derived balances, idempotent retries, conflicting idempotency payloads, payment history, overpayment rollback, invalid amounts, Staff read-only authorization, commit-failure rollback, one-time reversal, reversal idempotency, repeated-reversal rejection, and blocking of inconsistent ledgers. Python compilation passed. The frontend `npm run build` passed with TypeScript checking and Vite bundling.

The migration graph was verified with Alembic and reports `0011 (head)`. Downgrade guards refuse to remove non-empty payment data or signed reversal rows. A manual two-thread SQLite harness submitted the same payment concurrently and produced `201/201` with exactly one persisted payment; this validates uniqueness and idempotent retry handling but does not replace real MySQL/InnoDB concurrency verification.
