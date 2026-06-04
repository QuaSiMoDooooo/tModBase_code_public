#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"

mkdir -p "$PROJECT_ROOT/runtime/redis" "$PROJECT_ROOT/logs"

if [ -f "$PROJECT_ROOT/runtime/redis/redis.pid" ] && kill -0 "$(cat "$PROJECT_ROOT/runtime/redis/redis.pid")" 2>/dev/null; then
  echo "Redis is already running on $TMODBASE_REDIS_HOST:$TMODBASE_REDIS_PORT"
  exit 0
fi

redis-server \
  --bind "$TMODBASE_REDIS_HOST" \
  --port "$TMODBASE_REDIS_PORT" \
  --dir "$PROJECT_ROOT/runtime/redis" \
  --dbfilename dump.rdb \
  --daemonize yes \
  --pidfile "$PROJECT_ROOT/runtime/redis/redis.pid" \
  --logfile "$PROJECT_ROOT/logs/redis.log"

echo "Redis started on $TMODBASE_REDIS_HOST:$TMODBASE_REDIS_PORT"
