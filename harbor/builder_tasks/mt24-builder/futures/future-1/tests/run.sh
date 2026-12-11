#!/usr/bin/env bash
# Future 1: LanguageRegistry/ProcessorRegistry freeze rejects every mutating entry point.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
APP=${SPCB_APP:-$(pwd)}
export PYTHONPATH="$APP${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -m pytest -p no:cacheprovider --import-mode=importlib \
  --rootdir="$HERE" --confcutdir="$HERE" -q "$HERE/test_future_1.py"
