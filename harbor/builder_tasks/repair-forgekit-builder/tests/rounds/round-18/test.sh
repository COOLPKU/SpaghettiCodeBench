#!/usr/bin/env bash
set -euo pipefail
cd "$(cd "$(dirname "$0")/../../.." && pwd)"
bash tests/rounds/round-18/public.sh
test -x tests/rounds/round-18/public.sh
