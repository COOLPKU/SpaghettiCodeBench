#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
mkdir -p packages/libbase/build/debug; printf keep > packages/libbase/build/debug/sentinel; ./forge build --package libbase --profile release; test -f packages/libbase/build/release/libbase.a; test "$(cat packages/libbase/build/debug/sentinel)" = keep
