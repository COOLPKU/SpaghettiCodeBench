#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
APP=${REPOHEALTH_APP_DIR:-/app}
PYTHONPATH="$APP/environment/app:$APP" "${PYTHON_BIN:-python3}" -m pytest -q "$HERE/acceptance"
