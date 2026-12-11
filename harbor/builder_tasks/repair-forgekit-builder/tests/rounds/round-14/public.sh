#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
id=$RANDOM
tmp=packages/impact-unrelated-$id
name=impact-unrelated-$id
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"
printf '%s\n' '[package]' "name=$name" 'version=1.0' 'type=library' 'deps=' '[build]' 'command=make' >"$tmp/package.forge"
out=$(./forge impact libbase)
grep -q libbase <<<"$out"
grep -q app <<<"$out"
! grep -q "$name" <<<"$out"
