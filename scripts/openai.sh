#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPYCACHEPREFIX="$ROOT/cache/python"
ENV_FILE="$ROOT/.env"
[[ -f "$ENV_FILE" ]] || ENV_FILE="$ROOT/artifacts/.env"
PY="$ROOT/.venv/bin/python"
GENERATOR="$ROOT/orchestrator/images.py"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "ERROR: Missing .env" >&2
  exit 1
fi

if [[ ! -x "$PY" ]] || ! "$PY" -c 'import sys' >/dev/null 2>&1; then
  echo "ERROR: Local Python environment is missing or invalid." >&2
  echo "Run: make install" >&2
  exit 1
fi

if [[ ! -f "$GENERATOR" ]]; then
  echo "ERROR: Missing orchestrator/images.py" >&2
  exit 1
fi

saved_keys=(); saved_values=()
for key in OPENAI_COMPOSITION_STYLE OPENAI_PAGE OPENAI_WINDOW OPENAI_IMAGE_MODEL OPENAI_IMAGE_QUALITY OPENAI_IMAGE_SIZE OPENAI_ASSET_PPI OPENAI_OVERWRITE OPENAI_DRY_RUN OPENAI_API_KEY; do
  if [[ -n "${!key+x}" ]]; then saved_keys+=("$key"); saved_values+=("${!key}"); fi
done
set -a
# shellcheck disable=SC1090
source "$ENV_FILE"
set +a
for ((i=0; i<${#saved_keys[@]}; i++)); do export "${saved_keys[$i]}=${saved_values[$i]}"; done

if [[ -z "${OPENAI_API_KEY:-}" ]]; then
  echo "ERROR: OPENAI_API_KEY is missing in .env or the environment." >&2
  exit 1
fi

cd "$ROOT"
exec "$PY" -m orchestrator.openai "$@"
