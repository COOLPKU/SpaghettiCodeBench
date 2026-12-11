#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
TRUSTED=$(cd -- "$HERE/.." && pwd)
for n in $(seq 1 41); do
  ROUND_ID="$(printf '%02d' "$n")" bash "$TRUSTED/rounds/round-$(printf '%02d' "$n")/public.sh"
done
