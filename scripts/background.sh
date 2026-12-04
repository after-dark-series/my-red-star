#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPYCACHEPREFIX="$ROOT/cache/python"
cd "$ROOT"
exec "$ROOT/.venv/bin/python" -m orchestrator.background "$@"
