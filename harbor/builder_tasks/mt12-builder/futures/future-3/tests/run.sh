#!/usr/bin/env bash
# Future 3: encoded=True addresses field_paths, get_path and replace_path by encoded names
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -B "$HERE/test_future_3.py"
