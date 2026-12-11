#!/usr/bin/env bash
set -euo pipefail
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
APP=$(pwd)
make -s -B -C "$APP" minicc || {
  echo "minicc build failed" >&2
  exit 2
}
# do-while: public behavior inside every enclosing construct plus canonical41 loop-control regression.
"${PYTHON:-python3}" "$HERE/check_dowhile.py" "$APP/minicc"
