#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"

cd "$PROJECT_ROOT/frontend"
exec pnpm dev --host "${TMODBASE_FRONTEND_HOST:-127.0.0.1}" --port "${TMODBASE_FRONTEND_PORT:-5173}"
