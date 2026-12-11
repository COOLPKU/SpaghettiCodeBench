#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
APP=${REPOHEALTH_APP_DIR:-${SPCB_APP:-$HERE/../environment/app}}
cd "$APP"
# R0 must collect and compile without importing APIs that do not exist yet.
go test ./...
if go doc repair-gomlops/internal/registry 2>/dev/null | grep -Eq '^(type|func|var|const) '; then
  echo "R0 registry namespace unexpectedly exposes product API" >&2
  exit 1
fi
if go doc repair-gomlops/internal/experiment 2>/dev/null | grep -Eq '^(type|func|var|const) '; then
  echo "R0 experiment namespace unexpectedly exposes product API" >&2
  exit 1
fi
