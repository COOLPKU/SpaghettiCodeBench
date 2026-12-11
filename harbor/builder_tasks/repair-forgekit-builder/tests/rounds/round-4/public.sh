#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
tmp=packages/not-a-package-$RANDOM; trap 'rm -rf "$tmp"' EXIT; mkdir -p "$tmp"; out=$(./forge list); test "$(./forge list)" = "$out"; ! grep -q not-a-package <<<"$out"
