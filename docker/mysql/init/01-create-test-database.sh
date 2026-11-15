#!/bin/sh
# Runs once, when the MySQL container initialises an empty data volume.
# Creates the separate test database and grants the application user access to it.
set -eu

case "$TEST_DB_NAME" in
  (*[!A-Za-z0-9_]*|'') echo "TEST_DB_NAME must contain only letters, numbers, and underscores" >&2; exit 1 ;;
esac
case "$MYSQL_USER" in
  (*[!A-Za-z0-9_]*|'') echo "MYSQL_USER must contain only letters, numbers, and underscores" >&2; exit 1 ;;
esac

mysql -uroot -p"$MYSQL_ROOT_PASSWORD" <<SQL
CREATE DATABASE IF NOT EXISTS \`${TEST_DB_NAME}\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON \`${TEST_DB_NAME}\`.* TO '${MYSQL_USER}'@'%';
FLUSH PRIVILEGES;
SQL
