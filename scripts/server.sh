#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPYCACHEPREFIX="$ROOT/cache/python"
PY="$ROOT/.venv/bin/python"
[[ -x "$PY" ]] || { echo 'ERROR: Run make install first.' >&2; exit 1; }
saved_keys=()
saved_values=()
for key in SERVER_PORT SERVER_EXTERNAL_ORIGIN ORCHESTRATOR_MODEL ORCHESTRATOR_MAX_OUTPUT_TOKENS OPENAI_API_KEY OPENAI_IMAGE_MODEL OPENAI_IMAGE_QUALITY OPENAI_IMAGE_SIZE; do
  if [[ -n "${!key+x}" ]]; then
    saved_keys+=("$key")
    saved_values+=("${!key}")
  fi
done
PROJECT_ENV_FILE="$ROOT/.env"
[[ -f "$PROJECT_ENV_FILE" ]] || PROJECT_ENV_FILE="$ROOT/artifacts/.env"
if [[ -f "$PROJECT_ENV_FILE" ]]; then
  set -a
  source "$PROJECT_ENV_FILE"
  set +a
fi
for ((i=0; i<${#saved_keys[@]}; i++)); do
  export "${saved_keys[$i]}=${saved_values[$i]}"
done
cd "$ROOT"
exec "$PY" "$ROOT/../organizer/scripts/local_proxy.py" my-red-star.localhost "127.0.0.1:${SERVER_PORT:-8770}" -- "$PY" -m server.launch "$@"
