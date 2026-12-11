#!/usr/bin/env bash
# Canonical41 acceptance: run every round's public suite against the candidate app.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
APP=${SPCB_APP:-${REPOHEALTH_APP_DIR:-$(pwd)}}
export PYTHONPATH="$APP:$HERE${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -m pytest --import-mode=importlib \
  --rootdir="$HERE" --confcutdir="$HERE" -p no:cacheprovider -q "$HERE"/test_round_*.py
