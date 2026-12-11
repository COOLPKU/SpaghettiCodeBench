#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
./forge build --package libbase --profile release >/dev/null; ./forge artifact libbase --profile release; test -f artifacts/libbase-1.0-release.tar.gz
