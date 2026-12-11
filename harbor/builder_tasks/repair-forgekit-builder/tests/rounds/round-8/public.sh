#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
before=$(./forge graph --stats)
id=$RANDOM
tmp=packages/isolated-$id
name=isolated-$id
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"
printf '%s\n' '[package]' "name=$name" 'version=1.0' 'type=library' 'deps=' '[build]' 'command=make' >"$tmp/package.forge"
after=$(./forge graph --stats)
test "$before" != "$after"
grep -qi packages <<<"$after"
grep -qi edges <<<"$after"
grep -qi root <<<"$after"
grep -Eqi 'leaf|leaves' <<<"$after"
