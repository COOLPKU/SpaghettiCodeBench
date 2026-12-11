# Draft package tests. Run from any directory with `sh environment/app/test.sh`.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PYTHONPATH="$HERE" python -m pytest -q "$HERE/../../tests/rounds" "$HERE/../../tests/acceptance"
