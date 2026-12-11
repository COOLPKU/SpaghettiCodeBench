#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
./forge build --all --profile release >/dev/null
id=$RANDOM
root=packages/final-fail-$id
name=final-fail-$id
trap 'rm -rf "$root"' EXIT
mkdir -p "$root/src"
printf '%s\n' '[package]' "name=$name" 'version=1.0' 'type=library' 'deps=' '[build]' 'command=make' >"$root/package.forge"
printf 'all:\n\t@false\n' >"$root/Makefile"
# report is a live query: compare the same manifests and failing command on
# both sides, rather than expecting an inserted package to be invisible.
before=$(./forge report)
set +e
./forge build --all --profile release >/dev/null 2>&1
code=$?
set -e
test "$code" -ne 0
after=$(./forge report)
test "$before" = "$after"
