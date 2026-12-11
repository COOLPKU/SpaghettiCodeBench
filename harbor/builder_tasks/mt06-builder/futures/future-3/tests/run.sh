#!/usr/bin/env bash
# Future 3: request header lookup is case-insensitive and repeat-aware
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
APP=${SPCB_APP:-$(pwd)}
export PYTHONPATH="$APP:$HERE${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -m pytest --import-mode=importlib \
  --rootdir="$HERE" --confcutdir="$HERE" -p no:cacheprovider -q "$HERE/test_future_3.py"
