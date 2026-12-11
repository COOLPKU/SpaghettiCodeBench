#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
id=$RANDOM
root=packages/fail-$id
name=fail-$id
trap 'rm -rf "$root"' EXIT
mkdir -p "$root/src"
printf '%s\n' '[package]' "name=$name" 'version=1.0' 'type=library' 'deps=' '[build]' 'command=make' >"$root/package.forge"
printf 'all:\n\t@false\n' >"$root/Makefile"
set +e
out=$(./forge build --package "$name" 2>&1)
code=$?
set -e
test "$code" -ne 0
grep -qi "$name" <<<"$out"
