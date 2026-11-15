# Phase 10 Test and Transaction-Safety Review

## Execution result

The complete backend suite was executed with `pytest -ra -q`. The result was **76 passed, 5 skipped, 2 warnings**. The five skipped tests are the MySQL integration tests, each skipped because the test database was unreachable. The sandbox does not have Docker or a MySQL server installed, so the real MySQL integration tests could not be executed.

The MySQL-only command was also run explicitly in the prior verification cycle. It collected the five integration tests and skipped all five for the same unreachable-database reason. There was no application crash after the fixes. The two warnings are dependency deprecation warnings from the installed Starlette/TestClient stack.

The migration graph now reports `0011 (head)`. The MySQL migration test assertion was updated from the stale Phase 9/10 head to `0011`.

## Reliability and transaction-safety verification

Payment posting and reversal both lock the invoice row with `SELECT ... FOR UPDATE` on databases that support row locking. Each operation reconciles the stored invoice aggregate against `SUM(payments.amount)` before checking business rules and mutating data. The operation then changes the invoice aggregate, writes its payment ledger entry, and commits once. The API database dependency rolls back the session when a request raises.

Payment posting requires a globally unique idempotency key. Repeating an identical request returns the existing invoice state without adding another row. Reusing a key with a different payload returns a conflict. Reversals use a separate idempotency key, require a reason, create a linked negative payment entry, and can be retried safely. A payment can only be reversed once.

The tests verify partial/full payment, derived balances, supported methods, overpayment rollback, invalid amounts, Staff read-only authorization, forced commit-failure rollback, identical-request idempotency, conflicting-key rejection, one-time reversal, reversal retry idempotency, and repeated-reversal rejection.

The following important property remains unverified because MySQL was unavailable: actual InnoDB row-lock behavior under concurrent payment requests. The implementation uses the correct row-locking mechanism, but concurrency should still be tested against MySQL before production use.

## Remaining risks

| Severity | Finding | Impact | Recommended follow-up |
| --- | --- | --- | --- |
| High before production | Real MySQL integration and concurrency tests were not runnable in this environment | Migration DDL, MySQL enum/check behavior, InnoDB locking, and concurrent overpayment prevention remain unverified | Run the five integration tests against a real MySQL 8 test database and add a two-session concurrent-payment test |
| Medium | Reconciliation blocks mutations but does not automatically repair an inconsistent invoice | An operator still needs a controlled correction process if direct SQL or an older application version creates drift | Add an authorized reconciliation command/report in a future audit phase; never silently overwrite financial data |
| Medium | Reversal is implemented, but refunds involving external processors are not modeled separately | A ledger reversal records the accounting correction but does not prove that money was returned by a bank/card provider | Add processor settlement/refund fields only when external payment integration is approved |
| Medium | Currency is hardcoded as `PKR` in the payment/invoice frontend display | A configurable business currency can display incorrectly even though backend profile data is configurable | Load the business profile currency into the invoice/payment UI |
| Low | Payment history is only exposed under an invoice | There is no cross-invoice payment ledger or date/method reporting endpoint | Add a reporting/history endpoint only in a future reporting phase; do not introduce COGS or profit logic here |
| Low | Payment write authorization is role-based but there is no audit-log entry beyond `created_by_id` | The system records who created a payment but not request context or later security/audit events | Address with the planned audit-log/advanced-permissions phase |
| Low | Only issued invoices are returned by invoice history | Voided invoices and their payment history are not visible in the normal invoice list, although direct detail access may still exist | Define invoice void visibility and payment behavior in a future invoice-lifecycle phase |

## Conclusion

The requested idempotency, reconciliation, and payment-correction weaknesses are fixed. The payment implementation passes all runnable tests and has explicit rollback, retry, ledger-consistency, and reversal coverage. The main unresolved verification issue is environmental: real MySQL migration and concurrent-lock behavior cannot be certified until a MySQL 8 test database is available. COGS, profit, and reporting logic remain outside this work.
