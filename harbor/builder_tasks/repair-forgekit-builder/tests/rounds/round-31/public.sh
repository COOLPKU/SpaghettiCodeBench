#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
./forge build --package app --profile release >/dev/null; printf keep > .forge-unrelated; ./forge clean --all; test ! -d packages/libbase/build; test ! -d packages/app/build; test -f packages/libbase/package.forge; test -f .forge-unrelated; rm -f .forge-unrelated
