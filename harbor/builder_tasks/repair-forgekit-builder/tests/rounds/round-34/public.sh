#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
archive=$(find artifacts -name '*.tar.gz' | sort | head -1); test -n "$archive"; ./forge artifact verify "$archive"; cp "$archive" /tmp/forge-corrupt.tar.gz; truncate -s 20 /tmp/forge-corrupt.tar.gz; set +e; ./forge artifact verify /tmp/forge-corrupt.tar.gz >/dev/null 2>&1; code=$?; set -e; test "$code" -ne 0
