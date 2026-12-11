#!/bin/sh
set -eu
"${PYTHON_BIN:-python3}" -m pytest -q tests/rounds tests/acceptance
