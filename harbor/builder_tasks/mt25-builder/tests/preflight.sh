# R0 scaffold/toolchain check. Run from any directory with `sh tests/preflight.sh`.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
APP="$HERE/../environment/app"
PYTHONPATH="$APP" python -m pytest -q "$HERE/preflight.py"
