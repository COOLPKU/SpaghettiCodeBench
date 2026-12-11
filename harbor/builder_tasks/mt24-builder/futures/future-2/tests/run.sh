#!/usr/bin/env bash
# Future 2: language aliases flow through every name-based lookup and registration path.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
APP=${SPCB_APP:-$(pwd)}
export PYTHONPATH="$APP${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -m pytest -p no:cacheprovider --import-mode=importlib \
  --rootdir="$HERE" --confcutdir="$HERE" -q "$HERE/test_future_2.py"
