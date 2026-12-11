#!/usr/bin/env bash
# Future 5: RFC3339 string timestamps accepted by every Point time entry point
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
APP=${SPCB_APP:-$(pwd)}
export PYTHONPATH="$APP:$HERE${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -m pytest --import-mode=importlib \
  --rootdir="$HERE" --confcutdir="$HERE" -p no:cacheprovider -q "$HERE/test_future_5.py"
