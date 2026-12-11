#!/usr/bin/env bash
# Future 4: workspace ignore patterns apply to paths, load, load_all and classify.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
APP=${SPCB_APP:-$(pwd)}
export PYTHONPATH="$APP${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -m pytest -p no:cacheprovider --import-mode=importlib \
  --rootdir="$HERE" --confcutdir="$HERE" -q "$HERE/test_future_4.py"
