#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
id=$RANDOM
root=packages/levels-$id
name_a=levels-$id-a
name_b=levels-$id-b
name_join=levels-$id-join
trap 'rm -rf "${root}-a" "${root}-b" "${root}-join"' EXIT
mkdir -p "${root}-a" "${root}-b" "${root}-join"
printf '%s\n' '[package]' "name=$name_a" 'version=1.0' 'type=library' 'deps=libbase' '[build]' 'command=make' >"$root-a/package.forge"
printf '%s\n' '[package]' "name=$name_b" 'version=1.0' 'type=library' 'deps=libbase' '[build]' 'command=make' >"$root-b/package.forge"
printf '%s\n' '[package]' "name=$name_join" 'version=1.0' 'type=library' "deps=$name_a,$name_b" '[build]' 'command=make' >"$root-join/package.forge"
out=$(./forge plan --levels "$name_join")
grep -q "$name_a" <<<"$out"
grep -q "$name_b" <<<"$out"
grep -q "$name_join" <<<"$out"
