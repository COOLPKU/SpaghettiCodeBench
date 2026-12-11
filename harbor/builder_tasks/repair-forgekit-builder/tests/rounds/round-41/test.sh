#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "$0")/../../.." && pwd)"
bash tests/rounds/round-41/public.sh
printf "round-41 cumulative check passed\n"
