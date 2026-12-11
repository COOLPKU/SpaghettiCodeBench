#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
APP=${REPOHEALTH_APP_DIR:-${SPCB_APP:-/app}}
OUT=${VERIFIER_LOG_DIR:-/logs/verifier}
mkdir -p "$OUT"
ROUND_ID=41 REPOHEALTH_APP_DIR="$APP" SPCB_APP="$APP" "$HERE/acceptance/round-41/public.sh" >"$OUT/stdout.log" 2>"$OUT/stderr.log"
printf '1\n' >"$OUT/reward.txt"
