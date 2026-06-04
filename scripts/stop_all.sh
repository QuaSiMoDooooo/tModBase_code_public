#!/usr/bin/env bash
set -euo pipefail

"$(dirname "$0")/stop_redis.sh" || true
"$(dirname "$0")/stop_ollama.sh" || true
"$(dirname "$0")/stop_mysql.sh" || true
