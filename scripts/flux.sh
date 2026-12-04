#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPYCACHEPREFIX="$ROOT/cache/python"
PY="$ROOT/.venv/bin/python"
[[ -x "$PY" ]] || { echo 'ERROR: Run make install first.' >&2; exit 1; }
saved_keys=()
saved_values=()
for key in FLUX_PAGE FLUX_WINDOW FLUX_MODEL FLUX_TIMEOUT FLUX_DRY_RUN BFL_API_KEY; do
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
exec "$PY" -m orchestrator.flux "$@"
