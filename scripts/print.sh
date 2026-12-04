#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPYCACHEPREFIX="$ROOT/cache/python"
PY="$ROOT/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo "ERROR: Local Python environment is missing. Run: make install" >&2
  exit 1
fi
# Printing needs only XML and canonical assets; never source artifacts/.env.
cd "$ROOT"
exec "$PY" -m orchestrator.print "$@"
