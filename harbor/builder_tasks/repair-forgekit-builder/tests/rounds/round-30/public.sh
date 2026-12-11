#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
./forge build --package libbase --profile release >/dev/null; test -f packages/libbase/src/base.c; ./forge clean --package libbase --profile release; test ! -d packages/libbase/build/release; test -f packages/libbase/src/base.c
