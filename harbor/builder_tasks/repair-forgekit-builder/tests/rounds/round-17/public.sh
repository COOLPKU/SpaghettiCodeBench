#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
rm -rf packages/libbase/build/debug packages/libbase/build/release; ./forge build --package libbase --profile debug; test -f packages/libbase/build/debug/libbase.a; ./forge build --package libbase --profile release; test -f packages/libbase/build/release/libbase.a
