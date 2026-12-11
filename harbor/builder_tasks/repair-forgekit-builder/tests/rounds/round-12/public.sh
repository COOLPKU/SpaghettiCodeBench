#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
id=$RANDOM
root=packages/cycle-$id
name_a=cycle-$id-a
name_b=cycle-$id-b
trap 'rm -rf "${root}-a" "${root}-b"' EXIT
mkdir -p "${root}-a" "${root}-b"
printf '%s\n' '[package]' "name=$name_a" 'version=1.0' 'type=library' "deps=$name_b" '[build]' 'command=make' >"$root-a/package.forge"
printf '%s\n' '[package]' "name=$name_b" 'version=1.0' 'type=library' "deps=$name_a" '[build]' 'command=make' >"$root-b/package.forge"
set +e
out=$(./forge plan --all 2>&1)
code=$?
set -e
test "$code" -ne 0
grep -qiE 'cycle|circular' <<<"$out"
