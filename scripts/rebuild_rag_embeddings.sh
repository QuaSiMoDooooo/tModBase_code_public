#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"
source "$PROJECT_ROOT/scripts/env.sh"

PYTHONPATH="$PROJECT_ROOT/backend" python - <<'PY'
import asyncio
import json

from app.agent.service import rebuild_rag_embedding_index


async def main():
    result = await rebuild_rag_embedding_index()
    print(json.dumps(result, ensure_ascii=False, indent=2))


asyncio.run(main())
PY
