#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"

MYSQL_PID="$PROJECT_ROOT/runtime/mysql/mysql.pid"

if [ -f "$MYSQL_PID" ] && kill -0 "$(cat "$MYSQL_PID")" 2>/dev/null; then
  mysqladmin --protocol=TCP -h "$TMODBASE_MYSQL_HOST" -P "$TMODBASE_MYSQL_PORT" -u root shutdown || kill "$(cat "$MYSQL_PID")"
  rm -f "$MYSQL_PID"
  echo "MySQL stopped"
else
  echo "MySQL is not running"
fi
