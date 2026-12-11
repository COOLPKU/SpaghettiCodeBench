#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
out=$(./forge diagnose); grep -qi bash <<<"$out"; grep -qi tar <<<"$out"; grep -qi sha256sum <<<"$out"; grep -qi cc <<<"$out"
