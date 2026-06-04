#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"

if [ -f "$PROJECT_ROOT/runtime/redis/redis.pid" ] && kill -0 "$(cat "$PROJECT_ROOT/runtime/redis/redis.pid")" 2>/dev/null; then
  redis-cli -h "$TMODBASE_REDIS_HOST" -p "$TMODBASE_REDIS_PORT" shutdown || true
  rm -f "$PROJECT_ROOT/runtime/redis/redis.pid"
  echo "Redis stopped"
else
  echo "Redis is not running"
fi
