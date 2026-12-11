#!/usr/bin/env bash
# Future 5: pointer_apply runs ordered add/remove/replace/test operations through the pointer helpers
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -B "$HERE/test_future_5.py"
