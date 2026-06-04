#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"

cd "$PROJECT_ROOT/backend"
exec python -m uvicorn app.main:app --host "${TMODBASE_BACKEND_HOST:-127.0.0.1}" --port "${TMODBASE_BACKEND_PORT:-8000}"
