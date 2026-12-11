#!/usr/bin/env bash
# Future 1: __ignore_extra__ allowlist for undeclared input keys.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" "$HERE/test_future_1.py"
