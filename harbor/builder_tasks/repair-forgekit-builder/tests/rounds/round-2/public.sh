#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
saved=$(mktemp)
cp packages/libbase/package.forge "$saved"
trap 'cp "$saved" packages/libbase/package.forge; rm -f "$saved"' EXIT
printf '%s\n' '[package]' 'name=libbase' 'version=9.7' 'type=library' 'deps=' '[build]' 'command=make' > packages/libbase/package.forge
out=$(./forge list)
line=$(grep '^libbase' <<<"$out")
grep -q '9.7' <<<"$line"
grep -q library <<<"$line"
! grep -q make <<<"$line"
printf '\n[unknown-section]\n' >> packages/libbase/package.forge
if out=$(./forge list 2>&1); then
  echo "unknown manifest section was accepted" >&2
  exit 1
fi
grep -q unknown-section <<<"$out"
