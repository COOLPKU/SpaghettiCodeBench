#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
out=$(./forge report --json); grep -q 'packages' <<<"$out"; grep -q 'profile' <<<"$out"; test "$(./forge report --json)" = "$out"
