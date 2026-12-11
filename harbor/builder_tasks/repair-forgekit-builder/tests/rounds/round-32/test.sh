#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "$0")/../../.." && pwd)"
bash tests/rounds/round-32/public.sh
printf "round-32 cumulative check passed\n"
