#!/usr/bin/env bash
set -euo pipefail
app_dir="${REPOHEALTH_APP_DIR:-/app}"
exec bash "$app_dir/tests/run_tests.sh"
