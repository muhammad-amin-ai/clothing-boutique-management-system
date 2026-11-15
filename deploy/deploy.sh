#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/deploy/docker-compose.production.yml"
ENV_FILE="${ENV_FILE:-$ROOT_DIR/.env.production}"
COMPOSE=(docker compose --env-file "$ENV_FILE" -f "$COMPOSE_FILE")

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Missing $ENV_FILE. Copy .env.production.example and provide production secrets." >&2
  exit 1
fi
if [[ "$(stat -c '%a' "$ENV_FILE")" != "600" ]]; then
  echo "$ENV_FILE must be mode 600." >&2
  exit 1
fi

"${COMPOSE[@]}" config --quiet
"${COMPOSE[@]}" build --pull backend frontend
"${COMPOSE[@]}" up -d db

for attempt in {1..30}; do
  if "${COMPOSE[@]}" exec -T db sh -c 'mysqladmin ping -h 127.0.0.1 -u root -p"$MYSQL_ROOT_PASSWORD" --silent' >/dev/null 2>&1; then
    break
  fi
  if [[ "$attempt" == 30 ]]; then
    echo "MySQL did not become ready." >&2
    exit 1
  fi
  sleep 2
done

# Migrations are explicit and run before the application is exposed.
"${COMPOSE[@]}" run --rm --no-deps backend alembic upgrade head
"${COMPOSE[@]}" up -d backend frontend

for attempt in {1..30}; do
  if curl --fail --silent --show-error http://127.0.0.1:8080/ >/dev/null; then
    echo "Production stack is serving on the local listener." 
    exit 0
  fi
  sleep 2
done

echo "Frontend health check failed after startup." >&2
"${COMPOSE[@]}" ps
exit 1
