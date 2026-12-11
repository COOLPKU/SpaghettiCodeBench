#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
out=$(./forge show app); grep -q '^app' <<<"$out"; ! grep -q '^libbase' <<<"$out"
saved=$(mktemp)
cp packages/libbase/package.forge "$saved"
trap 'cp "$saved" packages/libbase/package.forge; rm -f "$saved"' EXIT
printf '%s\n' '[package]' 'name=libbase' 'version=9.7' 'type=library' 'deps=' '[build]' 'command=make' > packages/libbase/package.forge
out=$(./forge show libbase)
grep -q libbase <<<"$out"
grep -q '9.7' <<<"$out"
grep -q library <<<"$out"
grep -q make <<<"$out"
