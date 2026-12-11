#!/usr/bin/env bash
# Future 3: Semaphore.acquire_many reserves an all-or-nothing permit batch.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
exec "${PYTHON:-python3}" -B "$HERE/test_future_3.py"
