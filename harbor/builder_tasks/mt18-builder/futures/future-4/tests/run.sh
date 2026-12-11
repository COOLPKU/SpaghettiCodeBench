#!/usr/bin/env bash
# Future 4: __omit_defaults__ trims default-valued fields from unstructure.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" "$HERE/test_future_4.py"
