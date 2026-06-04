#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama binary is not installed in $PROJECT_ROOT/runtime/ollama/bin." >&2
  exit 1
fi

"$PROJECT_ROOT/scripts/start_ollama.sh"

for model in qwen3:32b gemma3:27b; do
  echo "Pulling $model into $OLLAMA_MODELS"
  HOME="$OLLAMA_HOME" OLLAMA_MODELS="$OLLAMA_MODELS" OLLAMA_HOST="$OLLAMA_HOST" ollama pull "$model"
done

echo "Installed Ollama models:"
HOME="$OLLAMA_HOME" OLLAMA_MODELS="$OLLAMA_MODELS" OLLAMA_HOST="$OLLAMA_HOST" ollama list
