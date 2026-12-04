#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
find "$ROOT/06_print" -type f -name '*.png' -delete
printf 'Removed generated PNG files from 06_print/.\n'
