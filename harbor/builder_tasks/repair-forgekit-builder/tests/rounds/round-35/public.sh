#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
archive=$(find artifacts -name '*.tar.gz' | sort | head -1); test -n "$archive"; got=$(./forge artifact checksum "$archive" | awk '{print $1}'); test "$got" = "$(sha256sum "$archive"|awk '{print $1}')"
