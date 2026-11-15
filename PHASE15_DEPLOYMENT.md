# Phase 15 — Production Deployment

## Delivery status

Phase 15 prepares the application for production deployment. It adds a reproducible Docker Compose production topology, container build definitions, a production environment template, migration/startup automation, database backup and guarded restore scripts, an HTTPS edge-proxy example, and this deployment runbook.

**A live production deployment was not performed in this sandbox.** No domain, public DNS record, certificate, production secret, or external server was changed. The instructions below are the verification path for an operator with access to the chosen production host and domain.

## Production topology

The prepared deployment uses the existing application architecture:

```text
Internet
   ↓ HTTPS :443
Host Nginx / TLS certificate
   ↓ HTTP on 127.0.0.1:8080
Frontend Nginx container
   ├── static React/Vite assets
   └── /api/* → backend:8000
                    ↓ internal Docker network
                 MySQL 8.0.46
```

The backend and database are not published directly to the internet. MySQL is reachable only on the internal Compose network, and the frontend is bound to localhost so the host-level HTTPS proxy remains the public entry point.

## Files added

- `deploy/docker-compose.production.yml` defines the production MySQL, backend, and frontend services.
- `deploy/backend.Dockerfile` builds a non-root Python 3.13 backend image with a health check.
- `deploy/frontend.Dockerfile` performs a locked npm build and serves the compiled application through Nginx.
- `deploy/nginx/frontend.conf` provides SPA fallback routing and internal API proxying.
- `deploy/nginx/edge.conf.example` is a host-level Nginx HTTPS and HTTP-redirect example.
- `.env.production.example` documents required runtime values without containing real secrets.
- `deploy/deploy.sh` validates configuration, builds images, starts MySQL, applies migrations, starts the application, and checks the local frontend.
- `deploy/backup.sh` creates compressed consistent MySQL dumps with checksums and retention cleanup.
- `deploy/restore.sh` verifies a checksum and requires an explicit `RESTORE-PRODUCTION` confirmation before replacing database data.

## 1. Production server setup

Use a maintained Ubuntu LTS or equivalent server with a static public IP, a DNS name, and enough storage for the database, backups, container images, and logs. Install Docker Engine with the official Docker repository, the Docker Compose plugin, Nginx, Certbot, and the Nginx Certbot plugin. Keep the host patched and enable automatic security updates according to the hosting policy.

Allow inbound traffic only for SSH from an administrator-controlled source and TCP ports 80 and 443. Do not publish MySQL port 3306 or the backend port 8000. Use SSH keys rather than password authentication, disable direct root SSH login, and configure a non-root deployment user with permission to run Docker.

Configure the host firewall before exposing the domain. Confirm that the server has sufficient disk space for the MySQL volume and at least the configured backup retention period. Backups must be copied to storage outside the host; a backup stored only beside the database does not protect against host loss.

## 2. Domain and HTTPS configuration

Create an `A` record for the production hostname, such as `boutique.example.com`, pointing to the server’s public IPv4 address. Add an `AAAA` record only when IPv6 is correctly configured and firewalled. Wait for DNS propagation and verify that the hostname resolves to the intended host.

Copy `deploy/nginx/edge.conf.example` to the host Nginx configuration directory and replace `boutique.example.com` with the real hostname. Initially install only the port-80 server block, verify that the ACME challenge path is reachable, and request a certificate with Certbot. Then enable the HTTPS server block, validate Nginx configuration with `nginx -t`, and reload Nginx.

The production CORS setting must contain the exact HTTPS frontend origin, for example `https://boutique.example.com`. Do not use a wildcard origin. `TRUSTED_HOSTS` must contain the exact domain and any explicitly required host aliases. The backend must run with `APP_ENV=production` and `DEBUG=false`.

Renew certificates automatically through the host’s Certbot timer. Verify renewal with a dry run and monitor certificate expiry through the hosting provider or a basic external uptime monitor.

## 3. Secrets and environment variables

Copy `.env.production.example` to `.env.production` on the production host and set mode `600`. Store it outside version control. Generate a long random `JWT_SECRET` with a password generator such as `openssl rand -hex 32`. Use a unique strong database password and a different strong MySQL root password. Do not reuse development or test credentials.

The environment file must contain:

- `APP_ENV=production` and `DEBUG=false`.
- An explicit HTTPS `CORS_ORIGINS` value.
- An explicit `TRUSTED_HOSTS` value.
- `JWT_SECRET`, `DB_PASSWORD`, and `DB_ROOT_PASSWORD`.
- Production database name, user, and internal database host.
- Pool and request-size settings appropriate for the host.

A managed secret store is preferable when the hosting platform provides one. If a secret store is unavailable, restrict file ownership and permissions, prevent `.env.production` from entering backups or source archives, and rotate secrets through a controlled maintenance procedure. Changing `JWT_SECRET` invalidates all existing access tokens and should be treated as a planned security event.

## 4. Database initialization and migrations

The production Compose file creates a persistent MySQL 8.0.46 volume. It does not use the test database for application traffic. Before the first deployment, confirm that the production database name and test database name differ.

Run deployment from a checked-out, reviewed release tag:

```bash
cp .env.production.example .env.production
chmod 600 .env.production
# Edit .env.production with production values.
./deploy/deploy.sh
```

The deployment script validates the Compose configuration, builds the backend and frontend images, starts MySQL, waits for the MySQL health check, runs `alembic upgrade head`, starts the backend and frontend, and checks the local frontend listener. Migrations run before the application is exposed through the host proxy.

Take a verified backup before every schema-changing release. Review migration downgrade behavior before production use. For destructive or irreversible data migrations, use a separate reviewed migration plan and do not assume an automatic downgrade is safe.

## 5. Production startup and health checks

After deployment, verify the service state:

```bash
docker compose --env-file .env.production -f deploy/docker-compose.production.yml ps
curl --fail https://boutique.example.com/
curl --fail https://boutique.example.com/api/v1/health
curl --fail https://boutique.example.com/api/v1/health/db
```

The frontend service health check verifies Nginx static serving. The backend container health check verifies the API liveness endpoint. The database health check verifies MySQL readiness. The database health endpoint should be monitored but should not be used as a public source of database details; it returns only generic connectivity status.

Confirm the login page loads, initial Owner setup is performed exactly once, login returns an access token, protected pages load, and a normal read-only Staff account cannot perform Manager/Admin/Owner mutations. Verify that browser requests use the HTTPS origin and that API requests do not reference localhost.

## 6. Logging and basic monitoring

The Compose services use bounded Docker JSON logs with rotation. Review logs with:

```bash
docker compose --env-file .env.production -f deploy/docker-compose.production.yml logs --tail=200 backend
```

Request IDs are returned by the API and included in error responses, allowing an operator to correlate a user-reported failure with backend logs. Never log passwords, JWT values, database URLs, or full payment details.

At minimum, monitor HTTP availability, frontend and backend container health, MySQL health, host CPU and memory, disk usage, MySQL volume usage, backup job success, backup age, and certificate expiry. Alert when the API health endpoint fails repeatedly, when disk usage approaches capacity, when backup age exceeds the allowed recovery-point objective, or when the certificate is close to expiry.

The current application does not ship a metrics backend or distributed tracing system. Those can be added later if operational volume requires them, but they are not necessary for the Phase 15 deployment bundle.

## 7. Backup strategy

Run `deploy/backup.sh` from a protected scheduled job at least daily, with a frequency chosen from the business recovery-point objective. The script uses `mysqldump --single-transaction` with routines, events, and triggers, compresses the result, writes a SHA-256 checksum, applies restrictive permissions, and removes files older than the configured retention period.

Store copies outside the application host. Recommended retention is daily backups for at least fourteen days, plus longer weekly or monthly copies according to business requirements. Encrypt backups at rest through the destination storage provider or an approved encryption process. Test restoration on a separate database or host at least periodically; an untested backup is not a recovery plan.

Example scheduled command:

```cron
15 2 * * * cd /srv/boutique && ENV_FILE=/srv/boutique/.env.production BACKUP_DIR=/srv/boutique/backups /srv/boutique/deploy/backup.sh >> /var/log/boutique-backup.log 2>&1
```

The sample schedule is illustrative. The operator must configure log rotation and copy the resulting files to independent storage.

## 8. Rollback considerations

For a code-only rollback, stop exposure through the host proxy or use the previous reviewed image/release, then restart the previous application version. Do not roll back application code across an incompatible database migration without a reviewed database plan.

Before each release, record the release identifier, current migration head, image digests, environment-file version, and backup filename. If a release fails after a backward-compatible migration, restore the previous application image and investigate. If data corruption or an incompatible schema change occurs, stop writes, preserve logs, take a current forensic backup, restore the last verified backup to an isolated location first, validate it, and then perform the controlled production restore with `deploy/restore.sh`.

`restore.sh` stops backend/frontend writes, verifies the checksum when present, requires the literal `RESTORE-PRODUCTION` confirmation, restores the dump, reapplies migrations, and starts the application. Database restoration is disruptive and can lose transactions after the backup point; it requires an operator decision and an incident record.

## 9. Verification checklist

A release is ready for production only after the operator confirms the following:

1. The release tag and image build are recorded.
2. `.env.production` has mode `600`, contains no placeholder secrets, and is excluded from version control.
3. DNS resolves to the intended host.
4. Ports 80 and 443 are reachable, while ports 3306 and 8000 are not publicly reachable.
5. HTTPS redirects work and the certificate is valid.
6. The exact HTTPS origin is configured in `CORS_ORIGINS`.
7. `TRUSTED_HOSTS` matches the production domain.
8. MySQL is healthy and its volume is persistent.
9. `alembic upgrade head` completes successfully.
10. The API, database health, frontend, login, and protected routes respond correctly.
11. A backup is created, checksummed, copied off-host, and recorded.
12. Logs are bounded and visible to the operator.
13. Monitoring and alert destinations are configured.
14. The rollback release and restoration procedure are known to the operator.

## Deployment limitations

This phase prepares deployment assets but does not perform an external production deployment. A real deployment still requires a selected hosting provider, server credentials, domain ownership, DNS changes, TLS certificate issuance, production secrets, firewall configuration, an off-host backup destination, and an operator-approved maintenance window. None of those external actions were performed by this implementation.

The existing application remains unchanged in business behavior. WAC, role enforcement, audit logging, transaction boundaries, report calculations, and API contracts are preserved.

## Validation performed for Phase 15

The deployment YAML structure and required service relationships were validated locally. All deployment shell scripts passed `bash -n`, the deployment security scan found no placeholder or hardcoded secret in runtime assets, and the Compose topology was verified to keep MySQL and the backend off public host ports. Docker Engine was not available in this sandbox, so an actual image build and `docker compose config` run must be performed on the target deployment host or a Docker-enabled CI runner.

The existing backend regression suite passed 106 tests with 5 MySQL tests skipped when run without database credentials. The current working copy’s live MySQL integration suite then passed 5/5 against MySQL 8.0.46. Frontend TypeScript checking and the Vite production build passed, with 162 modules transformed. These results validate the application and deployment inputs; they do not constitute an external production deployment.
