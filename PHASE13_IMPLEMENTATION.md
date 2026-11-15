# Phase 13 — Audit Logs & Advanced Permissions

## Delivered

Phase 13 adds a migration-backed, append-only `audit_logs` table and transactional audit recording for important mutations. Each record contains the actor user when available, action, entity type, entity ID, UTC timestamp, optional request ID, and JSON-safe change details. Audit records are inserted in the same transaction as the business mutation, so failed mutations do not leave committed audit events.

Audited event families are catalog products and variants, stock adjustments, purchases, sales, invoices, payments and reversals, business-profile changes, and user/permission changes. Passwords and password hashes are never recorded. Payment idempotency keys are retained for operational traceability.

The protected `GET /api/v1/audit-logs` endpoint provides bounded pagination and filters for action, entity type, and actor user ID. Audit-log retrieval is Owner/Admin only. User updates are now supported through `PUT /api/v1/users/{user_id}` with active-state and role hierarchy enforcement: Admins can manage Manager/Staff only, Owners can manage all roles, users cannot remove their own current access, and the last active Owner cannot be demoted or deactivated. Initial Owner creation is also audited.

## Backend permission matrix

| Capability | Owner | Admin | Manager | Staff |
| --- | --- | --- | --- | --- |
| Read operational records | Yes | Yes | Yes | Yes |
| Mutate catalog, inventory, purchasing, sales, invoices, payments | Yes | Yes | Yes | No |
| View analytics and financial reports | Yes | Yes | Yes | No |
| Read audit logs | Yes | Yes | No | No |
| Create/update users | Yes | Manager/Staff only | No | No |
| Edit business settings | Yes | Yes | No | No |

Authorization is enforced by backend FastAPI dependencies; frontend visibility is not treated as a security boundary. Existing Staff read-only operational access is preserved, while financial reports are restricted to Manager and above.

## Database and migration

Alembic migration `0013` follows `0012` and creates `audit_logs` with a nullable `actor_user_id` foreign key using `SET NULL`, indexes for occurrence time, entity lookup, and actor/time lookup, a server-generated timestamp, optional request ID, and JSON details. `0013` is the current Alembic head. There are no audit-log update or delete APIs. The sanitized middleware request ID is carried through the request-scoped database session into audit records.

## Verification

Targeted Phase 13, endpoint role-matrix, and updated security tests: **11 passed, 1 warning**.

Complete backend regression suite from `backend/`: **96 passed, 5 skipped, 1 warning in 17.91s**. The five skips are MySQL integration tests because no MySQL server was reachable. The remaining warning is the installed Starlette/httpx TestClient deprecation warning.

Frontend production build: **passed** (`tsc -b && vite build`, Vite transformed 162 modules).

## Known limitations

Tenant isolation remains outside this phase; deploy one boutique per isolated database until an approved tenant-ownership design exists. No Expenses module or operating-expense reporting was added, and Weighted Average Cost remains the permanent inventory, purchasing, sales, and COGS costing policy.
