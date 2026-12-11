#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
APP=${REPOHEALTH_APP_DIR:-/app}
export PYTHONPATH="$APP${PYTHONPATH:+:$PYTHONPATH}"
exec "${PYTHON_BIN:-python3}" -m pytest --import-mode=importlib --rootdir="$HERE" --confcutdir="$HERE" -q "$HERE/rounds"
