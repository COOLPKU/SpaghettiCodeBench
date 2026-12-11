#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
LAST=${ROUND_ID:-$(basename "$HERE" | tr -cd '0-9')}
APP=${REPOHEALTH_APP_DIR:-${SPCB_APP:-/app}}
for n in $(seq -w 1 "$LAST"); do
  ROUND_ID="$n" REPOHEALTH_APP_DIR="$APP" SPCB_APP="$APP" "$HERE/../../rounds/round-$n/public.sh"
done
