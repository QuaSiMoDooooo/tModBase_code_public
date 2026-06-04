#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"

mkdir -p "$PROJECT_ROOT/runtime/ollama/models" "$PROJECT_ROOT/runtime/ollama/tmp" "$OLLAMA_HOME" "$PROJECT_ROOT/logs"

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama binary is not installed in $PROJECT_ROOT/runtime/ollama/bin." >&2
  echo "Install it inside the project first, then rerun this script." >&2
  exit 1
fi

if curl -sS --connect-timeout 2 "http://$OLLAMA_HOST/api/version" >/dev/null 2>&1; then
  echo "Ollama is already running at $OLLAMA_HOST"
  exit 0
fi

if command -v setsid >/dev/null 2>&1; then
  setsid env HOME="$OLLAMA_HOME" OLLAMA_MODELS="$OLLAMA_MODELS" OLLAMA_HOST="$OLLAMA_HOST" \
    ollama serve > "$PROJECT_ROOT/logs/ollama.log" 2>&1 < /dev/null &
else
  HOME="$OLLAMA_HOME" OLLAMA_MODELS="$OLLAMA_MODELS" OLLAMA_HOST="$OLLAMA_HOST" nohup ollama serve \
    > "$PROJECT_ROOT/logs/ollama.log" 2>&1 < /dev/null &
fi
echo $! > "$PROJECT_ROOT/runtime/ollama/ollama.pid"

for _ in $(seq 1 30); do
  if curl -sS --connect-timeout 2 "http://$OLLAMA_HOST/api/version" >/dev/null 2>&1; then
    echo "Ollama started at $OLLAMA_HOST"
    exit 0
  fi
  sleep 1
done

echo "Failed to start Ollama. Check $PROJECT_ROOT/logs/ollama.log" >&2
exit 1
