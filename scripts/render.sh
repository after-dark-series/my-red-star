#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPYCACHEPREFIX="$ROOT/cache/python"
ENV_FILE="$ROOT/.env"
[[ -f "$ENV_FILE" ]] || ENV_FILE="$ROOT/artifacts/.env"
PY="$ROOT/.venv/bin/python"

if [[ ! -x "$PY" ]] || ! "$PY" -c 'import sys' >/dev/null 2>&1; then
  echo "ERROR: Local Python environment is missing or invalid." >&2
  echo "Run: make install" >&2
  exit 1
fi

# Explicit shell/Make choices override the saved defaults.
render_overrides=()
for render_key in RENDER_SOURCE RENDER_OUTPUT RENDER_PAGE RENDER_PREFLIGHT PAGE_WIDTH_MM PAGE_HEIGHT_MM DPI BLEED; do
  if [[ -n "${!render_key-}" ]]; then
    render_overrides+=("$render_key=${!render_key}")
  fi
done
if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi
for render_setting in ${render_overrides[@]+"${render_overrides[@]}"}; do
  export "$render_setting"
done

cd "$ROOT"
exec "$PY" -m orchestrator.render
