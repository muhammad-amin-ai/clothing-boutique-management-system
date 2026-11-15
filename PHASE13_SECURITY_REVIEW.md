# Phase 13 Security and Role-Enforcement Review

## Review conclusion

The Phase 13 implementation was reviewed against the authoritative project rules, the complete backend route surface, authentication dependencies, user-management services, audit model/service/API, Alembic migration, tests, and frontend build. The review found two correctable implementation gaps and no unresolved authorization bypass in the reviewed mutation surface.

The two defects were fixed:

1. **Initial owner creation was not audited.** The bootstrap owner is now recorded as a `user.created` event with `initial_setup: true`, actor equal to the created owner, and no password material.
2. **Audit records did not inherit the sanitized HTTP request ID.** The request-scoped database dependency now stores the middleware-generated request ID in `Session.info`, and audit recording uses that value by default.

An additional hardening rule was implemented: the last active Owner cannot be demoted or deactivated, and a user cannot remove their own current access.

## Authentication review

Every protected endpoint resolves the user from the database using the JWT subject rather than trusting the role claim in the token. This is important because role changes and deactivation take effect for existing tokens: `get_current_user` checks both current database activity state and the current database role. JWTs require the access-token type and are verified with the configured algorithm and secret. Passwords use Argon2 hashing and verification.

Unauthenticated bootstrap and login are intentionally public. Owner setup is one-time guarded by both a user-count check and the unique `owner_setup_slot` constraint. Logout requires authentication, although tokens are intentionally short-lived and stateless.

## Authorization review

Backend role dependencies cover all business mutations reviewed:

| Surface | Required role |
| --- | --- |
| Catalog departments, categories, products, and variants | Owner/Admin/Manager |
| Stock movements and adjustments | Owner/Admin/Manager |
| Suppliers and purchases | Owner/Admin/Manager for mutations |
| Sales | Owner/Admin/Manager for creation |
| Invoices and payments | Owner/Admin/Manager for mutations |
| Customers | Owner/Admin/Manager for create/update |
| Business-profile changes | Owner/Admin |
| User list/create/update | Owner/Admin, with Admin hierarchy restrictions |
| Analytics and financial reports | Owner/Admin/Manager |
| Audit-log retrieval | Owner/Admin |

Staff retains read-only access to operational records. Staff is denied analytics/financial reports and audit logs. Authorization is implemented in FastAPI dependencies and is therefore enforced even if a frontend control is bypassed.

Admin restrictions prevent creation of Owner/Admin accounts and prevent modification of existing Owner/Admin accounts. Owner self-demotion/deactivation is rejected, and the final active Owner cannot be removed through the user-update service.

## Audit integrity and privacy review

Audit events are inserted into the same SQLAlchemy transaction as the associated mutation. If a mutation commit fails, the business record and its audit event roll back together. The audit API exposes no update or delete route. The database foreign key nulls the actor reference if a user is deleted while preserving the historical event.

Details are passed through a JSON-safety conversion for dates, datetimes, decimals, dictionaries, and sequences. User audit details include email, role, name, and active state, but never passwords or password hashes. Payment details include the idempotency key for reconciliation; this is not an authentication credential.

The request ID is generated or accepted only when it matches the middleware safe-character and length policy. The same sanitized value is returned in the response and stored in audit records through the request-scoped session.

## Database and migration review

Migration `0013` is the current Alembic head and creates `audit_logs` with actor foreign-key integrity, occurrence/entity/actor indexes, JSON details, and a server-generated timestamp. The SQLAlchemy model uses a portable `func.now()` default for SQLite test compatibility while the migration emits a database server timestamp. The migration is separate from prior phases and does not alter Weighted Average Cost behavior.

## Static scan results

The review scanned mutation route declarations, authorization dependency usage, secret-like literals, audit calls, request-ID propagation, forbidden alternative costing terms, and forbidden Expenses scope terms. No real secret literal, FIFO/LIFO implementation, or Expenses module/API was found in application code. All reviewed mutating business routes have an explicit role dependency, apart from the intentionally public setup/login/logout flows.

An exhaustive endpoint role-contract test now enumerates the endpoint routers directly. It verifies that every non-public route has a backend authentication dependency, every mutating route has the expected role dependency, and the intentionally public liveness/database-health/setup/login routes are explicitly allowlisted. API tests exercise Owner, Admin, Manager, and Staff tokens against operational reads, analytics, financial reports, audit logs, user management, and business settings.

## Verification results

- Endpoint role-matrix plus Phase 13/security tests: **11 passed, 1 known Starlette/httpx TestClient deprecation warning**.
- Complete backend suite across Phases 1–13: **96 passed, 5 skipped, 1 warning in 17.91 seconds**.
- The five skips are MySQL integration tests because no MySQL server was reachable in the sandbox.
- Backend compilation and migration validation: **passed**; Alembic head is `0013`.
- Frontend TypeScript and production build: **passed**; Vite transformed 162 modules.

## Residual risks and limitations

The application remains designed for one boutique per isolated database; shared-database tenant isolation is not implemented. The audit API is backend-only and does not yet have a dedicated frontend administration page. Database-level prevention of direct administrator edits to audit rows is outside the current migration and would require database permissions or triggers in a future production-hardening phase. These are documented limitations rather than unresolved Phase 13 test failures.
