#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "$0")/../../.." && pwd)"
bash tests/rounds/round-1/public.sh
printf "round-1 cumulative check passed\n"
