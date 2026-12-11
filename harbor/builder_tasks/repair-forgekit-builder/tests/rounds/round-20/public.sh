#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
rm -rf packages/app/build packages/libbase/build; ./forge build --package app --profile release; test -f packages/libbase/build/release/libbase.a; test -f packages/app/build/release/app
