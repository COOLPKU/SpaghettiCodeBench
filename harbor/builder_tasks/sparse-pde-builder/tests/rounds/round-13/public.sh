#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
ROUND_ID=${ROUND_ID:-$(basename "$HERE" | tr -cd '0-9')}
export ROUND_ID
exec "$HERE/../../support/check_round.sh"
