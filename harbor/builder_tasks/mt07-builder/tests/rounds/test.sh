#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
ROUND=${ROUND:-1}
APP=${REPOHEALTH_APP_DIR:-/app}
PYTHONPATH="$APP/environment/app:$APP" "${PYTHON_BIN:-python3}" -m pytest -q "$HERE/round-$(printf "%02d" "$ROUND")"
