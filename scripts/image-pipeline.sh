#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPYCACHEPREFIX="$ROOT/cache/python"
PY="$ROOT/.venv/bin/python"
if [[ ! -x "$PY" ]]; then
  echo 'ERROR: Run make install first.' >&2
  exit 1
fi
# Explicit shell/Make settings win over saved defaults. Never print credentials.
saved_keys=()
saved_values=()
for key in OPENAI_COMPOSITION_STYLE OPENAI_COMPOSITION_CONTEXT_IMAGE OPENAI_PAGE OPENAI_WINDOW OPENAI_DECOMPOSITION_LAYER OPENAI_DECOMPOSITION_OBJECTS OPENAI_DECOMPOSITION_IMAGE OPENAI_OBJECT OPENAI_OBJECT_OUTPUT OPENAI_OBJECT_USE_SOURCE OPENAI_OBJECT_CONTEXT_IMAGE OPENAI_IMAGE_MODEL OPENAI_IMAGE_QUALITY OPENAI_IMAGE_SIZE OPENAI_ASSET_PPI OPENAI_OVERWRITE OPENAI_DRY_RUN OPENAI_API_KEY; do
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
stage="${1:-}"; shift || true
case "$stage" in composition|object|decomposition) ;; *) echo 'ERROR: Expected composition, object or decomposition.' >&2; exit 1 ;; esac
cd "$ROOT"
exec "$PY" -m "orchestrator.$stage" "$@"
