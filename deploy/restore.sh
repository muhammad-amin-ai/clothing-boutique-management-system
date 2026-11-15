#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/deploy/docker-compose.production.yml"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/.env.production}"
BACKUP="${1:-}"
COMPOSE=(docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE")

[[ -f "$BACKUP" ]] || { echo "Usage: $0 /secure/path/backup.sql.gz" >&2; exit 1; }
[[ -f "$BACKUP.sha256" ]] && sha256sum --check "$BACKUP.sha256"

read -r -p "This replaces all data in the production database. Type RESTORE-PRODUCTION to continue: " confirmation
[[ "$confirmation" == "RESTORE-PRODUCTION" ]] || { echo "Restore cancelled."; exit 1; }

"${COMPOSE[@]}" stop backend frontend
zcat -- "$BACKUP" | "${COMPOSE[@]}" exec -T db sh -c 'exec mysql -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"'
"${COMPOSE[@]}" run --rm --no-deps backend alembic upgrade head
"${COMPOSE[@]}" up -d backend frontend
