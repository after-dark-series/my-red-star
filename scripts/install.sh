#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPYCACHEPREFIX="$ROOT/cache/python"
export PIP_CACHE_DIR="$ROOT/cache/pip"
VENV="$ROOT/.venv"
REQ="$ROOT/requirements-print.txt"

die() {
  echo "ERROR: $*" >&2
  exit 1
}

find_python() {
  if [[ -n "${PYTHON_BIN:-}" ]]; then
    [[ -x "$PYTHON_BIN" ]] || die "PYTHON_BIN is not executable: $PYTHON_BIN"
    printf '%s\n' "$PYTHON_BIN"
    return
  fi

  for py in \
    /opt/homebrew/bin/python3 \
    /usr/local/bin/python3 \
    python3
  do
    if [[ "$py" == /* ]]; then
      [[ -x "$py" ]] && {
        printf '%s\n' "$py"
        return
      }
    elif command -v "$py" >/dev/null 2>&1; then
      command -v "$py"
      return
    fi
  done

  die "Python 3 was not found."
}

[[ -f "$REQ" ]] || die "Missing requirements.txt: $REQ"

PYTHON="$(find_python)"

echo "[install] Python: $PYTHON"

if [[ ! -x "$VENV/bin/python" ]]; then
  echo "[install] Creating .venv..."
  rm -rf "$VENV"
  "$PYTHON" -m venv "$VENV"
fi

VENV_PY="$VENV/bin/python"

echo "[install] Installing requirements..."
"$VENV_PY" -m pip install \
  --disable-pip-version-check \
  -r "$REQ"

echo "[install] Done."
