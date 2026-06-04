#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"

PID_FILE="$PROJECT_ROOT/runtime/ollama/ollama.pid"
if [ -f "$PID_FILE" ]; then
  pid="$(cat "$PID_FILE")"
  if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
    kill "$pid"
    rm -f "$PID_FILE"
    echo "Ollama stopped"
    exit 0
  fi
  rm -f "$PID_FILE"
fi

pkill -f "$PROJECT_ROOT/runtime/ollama/bin/ollama serve" 2>/dev/null || true
echo "Ollama is not running"
