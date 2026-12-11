#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
id=$RANDOM
tmp=packages/continued-$id
name=continued-$id
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"
printf '%s\n' "name=$name" 'version=1.0' 'type=library' 'deps=libbase, \' ' libcrypto' 'command=make' >"$tmp/package.forge"
out=$(./forge list)
grep -q "$name" <<<"$out"
! grep -q '\\' <<<"$out"
