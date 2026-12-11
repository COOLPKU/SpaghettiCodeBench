#!/usr/bin/env bash
# Future 1: omit_defaults applies to asdict_shallow, asdict_encoded_shallow and asdict
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -B "$HERE/test_future_1.py"
