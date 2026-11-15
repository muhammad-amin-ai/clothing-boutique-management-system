# Phase 14 — Production Hardening

## Scope

Phase 14 hardens the existing clothing boutique application without adding a business module or changing the permanent Weighted Average Cost method. The review covered authentication, authorization, validation, error handling, database access, query behavior, transaction boundaries, frontend behavior, configuration, logging, dependencies, and the existing Docker Compose database setup.

## Implemented hardening

The API now validates explicit trusted hosts and rejects wildcard host configuration. Production startup rejects HTTP CORS origins, placeholder JWT secrets, placeholder database passwords, debug mode, unsupported JWT algorithms, unsafe test-database reuse, and invalid request-size limits. Production configuration is represented in `.env.example` with `TRUSTED_HOSTS` and `MAX_REQUEST_BODY_BYTES`.

A production boundary middleware now assigns safe request IDs, rejects requests whose declared body exceeds the configured limit, catches unexpected exceptions without exposing internal details, and adds `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cache-Control: no-store`, and production HSTS headers. Trusted-host middleware is enabled at the ASGI boundary, while CORS remains restricted to configured origins.

Sales creation no longer runs one stock aggregation query per line item. It locks all requested variants, calculates stock for all variants with one grouped query, and then uses the existing immutable cost snapshots and transaction boundary. The catalog variant-list path no longer loads the entire product and its variants merely to verify that the product exists. Existing indexes were reviewed against the report, sales, invoice, payment, and stock-movement query paths; the existing composite indexes already cover the demonstrated access patterns, so no speculative migration was added.

Docker Compose received safer lifecycle and privilege defaults (`init`, graceful stop time, and `no-new-privileges`). The MySQL initialization script now validates database and user identifiers before interpolating them into SQL. `.dockerignore` prevents environment files, dependencies, caches, generated files, and local databases from entering a future build context.

The gross-profit page retained its WAC explanation and removed an unnecessary out-of-scope terminology reference. Existing loading, empty, error, route-boundary, and responsive table behavior was reviewed and preserved; the frontend build remains clean.

## Tests and verification

Focused Phase 14, sales, and catalog tests passed: **15 passed, 1 warning**. The full backend suite passed: **101 passed, 5 skipped, 1 warning in 18.47 seconds**. The five skipped tests are MySQL integration tests because MySQL was not reachable in the sandbox. The warning is the installed Starlette/httpx TestClient deprecation warning.

Ruff lint passed and all 94 backend files are formatter-clean. Backend compilation passed. Alembic migration head remains `0013`; no database migration was required because the current schema already contains the relevant query-supporting indexes.

The frontend TypeScript typecheck and Vite production build passed, transforming 162 modules. Scope, secret-pattern, and shell-script syntax scans passed. Docker CLI was not installed in the sandbox, so `docker compose config` could not be executed; the Compose file and shell initializer were reviewed, and `sh -n` passed for the initializer.

## Remaining limitations

The request-size middleware rejects oversized requests when a valid `Content-Length` header is supplied. A reverse proxy or ingress should also enforce body limits for chunked requests and provide rate limiting before production exposure. Rate limiting is intentionally not implemented because the project has no Redis or other shared limiter requirement and the instructions prohibit unnecessary dependencies.

The existing token is stored in browser local storage. This is a known browser threat-surface tradeoff in the current architecture; a future approved security phase could evaluate an HTTP-only cookie/session design with CSRF protection. The existing backend role enforcement remains authoritative regardless of frontend state.

MySQL integration and real container startup require a host with Docker and MySQL 8. They were not available in this sandbox. Phase 15 deployment work remains intentionally out of scope.
