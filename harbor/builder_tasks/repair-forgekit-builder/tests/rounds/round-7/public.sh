#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
id=$RANDOM
tmp=packages/bad-edge-$id
name=bad-edge-$id
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"
printf '%s\n' '[package]' "name=$name" 'version=1.0' 'type=library' 'deps=absent-edge' '[build]' 'command=make' >"$tmp/package.forge"
set +e
out=$(./forge deps "$name" 2>&1)
code=$?
set -e
test "$code" -ne 0
grep -q "$name" <<<"$out"
grep -q absent-edge <<<"$out"
