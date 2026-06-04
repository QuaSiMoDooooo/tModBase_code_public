#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"

MYSQL_DATA="$PROJECT_ROOT/runtime/mysql/data"
MYSQL_SOCKET="$PROJECT_ROOT/runtime/mysql/mysql.sock"
MYSQL_PID="$PROJECT_ROOT/runtime/mysql/mysql.pid"
MYSQL_LOG="$PROJECT_ROOT/logs/mysql.log"
MYSQLD_USER_ARG=()
if [ -n "${TMODBASE_MYSQLD_USER:-}" ]; then
  MYSQLD_USER_ARG=(--user="$TMODBASE_MYSQLD_USER")
fi

mkdir -p "$MYSQL_DATA" "$PROJECT_ROOT/runtime/mysql" "$PROJECT_ROOT/logs"

if [ -f "$MYSQL_PID" ] && kill -0 "$(cat "$MYSQL_PID")" 2>/dev/null; then
  echo "MySQL is already running on $TMODBASE_MYSQL_HOST:$TMODBASE_MYSQL_PORT"
  exit 0
fi

if [ ! -d "$MYSQL_DATA/mysql" ]; then
  mysqld --initialize-insecure --datadir="$MYSQL_DATA" --log-error="$MYSQL_LOG" "${MYSQLD_USER_ARG[@]}"
fi

mysqld \
  --datadir="$MYSQL_DATA" \
  "${MYSQLD_USER_ARG[@]}" \
  --socket="$MYSQL_SOCKET" \
  --pid-file="$MYSQL_PID" \
  --port="$TMODBASE_MYSQL_PORT" \
  --bind-address="$TMODBASE_MYSQL_HOST" \
  --log-error="$MYSQL_LOG" \
  --daemonize

for _ in $(seq 1 60); do
  if mysqladmin --protocol=TCP -h "$TMODBASE_MYSQL_HOST" -P "$TMODBASE_MYSQL_PORT" -u root ping >/dev/null 2>&1; then
    echo "MySQL started on $TMODBASE_MYSQL_HOST:$TMODBASE_MYSQL_PORT"
    exit 0
  fi
  sleep 1
done

echo "MySQL did not become ready. See $MYSQL_LOG" >&2
exit 1
