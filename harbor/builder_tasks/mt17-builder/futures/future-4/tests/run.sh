#!/usr/bin/env bash
# Future 4: register_unstructure_hook applies to unstructure and roundtrip alike.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -B "$HERE/test_future_4.py"
