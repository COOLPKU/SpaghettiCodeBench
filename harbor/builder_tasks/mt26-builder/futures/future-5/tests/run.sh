#!/usr/bin/env bash
# Future 5: strict=True rejects ragged CSV records in every header-keyed CSV API
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -B "$HERE/test_future_5.py"
