#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
out=$(./forge plan --all); a=$(grep -n '^libbase$' <<<"$out"|cut -d: -f1); b=$(grep -n '^app$' <<<"$out"|cut -d: -f1); test "$a" -lt "$b"
