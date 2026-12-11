#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
APP=${REPOHEALTH_APP_DIR:-${SPCB_APP:-$HERE/../../environment/app}}
for n in $(seq 1 41); do
  echo "PUBLIC_ROUND=$n"
  (cd "$APP" && REPOHEALTH_APP_DIR="$APP" SPCB_APP="$APP" bash "$HERE/../rounds/round-$n/public.sh")
done
