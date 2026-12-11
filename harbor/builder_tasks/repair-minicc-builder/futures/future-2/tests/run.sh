#!/usr/bin/env bash
set -euo pipefail
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
APP=$(pwd)
make -s -B -C "$APP" minicc || {
  echo "minicc build failed" >&2
  exit 2
}
# default parameters: public behavior across every call path plus canonical41 regression.
"${PYTHON:-python3}" "$HERE/check_defaults.py" "$APP/minicc"
