#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
rm -rf packages/app/build packages/libbase/build; out=$(./forge build --dry-run app --profile debug); grep -q app <<<"$out"; test ! -d packages/app/build; test ! -d packages/libbase/build
