#!/usr/bin/env bash
set -euo pipefail
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
APP=$(pwd)
make -s -B -C "$APP" minicc || {
  echo "minicc build failed" >&2
  exit 2
}
# conditional expression: public behavior at every expression position plus canonical41 regression.
"${PYTHON:-python3}" "$HERE/check_conditional.py" "$APP/minicc"
