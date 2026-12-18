#!/usr/bin/env bash
# Thin command-line wrapper for the Python-based Orbit Space generators.
set -Eeuo pipefail

if ! command -v python3 >/dev/null 2>&1; then
  printf '%s\n' \
    "Error: Python 3 is required to generate the error pages and gallery, but 'python3' was not found." \
    "Install Python 3 (for example: sudo apt install python3) and run this script again." >&2
  exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec python3 -B "${SCRIPT_DIR}/generate.py" "$@"
