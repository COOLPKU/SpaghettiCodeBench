#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
# The cache record location/encoding is not part of R23's contract. Inspect
# persisted digests without depending on R29's cache-status command.
recorded_digests() {
  find . -type f ! -path './.git/*' ! -path './tests/*' \
    ! -path './packages/*/src/*' ! -path './packages/*/build/*' \
    ! -name forge ! -name Makefile ! -name package.forge \
    -exec grep -I -E -o -h '[[:xdigit:]]{64}' {} \; | LC_ALL=C sort -u
}
./forge build --package libbase --profile release >/dev/null
before=$(recorded_digests)
test -n "$before"
./forge build --package libbase --profile release >/dev/null
after=$(recorded_digests)
test "$before" = "$after"
