#!/usr/bin/env bash
set -euo pipefail
trusted_tests="$(cd "$(dirname "$0")/.." && pwd)"
cd "${REPOHEALTH_APP_DIR:-/app}"
# R0 preflight checks an empty scaffold; only cumulative product checks belong here.
for n in $(seq 1 41); do
  bash "$trusted_tests/rounds/round-$n/public.sh"
done
