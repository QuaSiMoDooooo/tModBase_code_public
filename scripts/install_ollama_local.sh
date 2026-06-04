#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"

VERSION="${OLLAMA_VERSION:-v0.24.0}"
ARCHIVE="$PROJECT_ROOT/runtime/ollama/downloads/ollama-linux-amd64.tar.zst"
URL="https://github.com/ollama/ollama/releases/download/$VERSION/ollama-linux-amd64.tar.zst"

mkdir -p "$PROJECT_ROOT/runtime/ollama/downloads" "$PROJECT_ROOT/runtime/ollama/bin" "$PROJECT_ROOT/runtime/ollama/models" "$OLLAMA_HOME"

if command -v ollama >/dev/null 2>&1; then
  echo "Ollama already available: $(command -v ollama)"
  ollama --version || true
  exit 0
fi

echo "Downloading Ollama $VERSION to $ARCHIVE"
curl -L --fail --continue-at - --retry 5 --connect-timeout 30 -o "$ARCHIVE" "$URL"

echo "Extracting Ollama into $PROJECT_ROOT/runtime/ollama"
zstd -dc "$ARCHIVE" | tar -xf - -C "$PROJECT_ROOT/runtime/ollama"

if [ ! -x "$PROJECT_ROOT/runtime/ollama/bin/ollama" ]; then
  echo "Expected binary not found: $PROJECT_ROOT/runtime/ollama/bin/ollama" >&2
  exit 1
fi

HOME="$OLLAMA_HOME" "$PROJECT_ROOT/runtime/ollama/bin/ollama" --version
echo "Ollama installed locally. Models will be stored in $OLLAMA_MODELS"
