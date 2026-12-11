#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
id=$RANDOM
tmp="packages/r1-data-$id"
name="r1-data-$id"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp"
printf '%s\n' "name=$name" 'version=9.7' 'type=plugin' 'deps=libbase,app' 'command=make' >"$tmp/package.forge"
out=$(./forge list)
line=$(grep "$name" <<<"$out")
grep -q "$name" <<<"$line"
grep -q '9.7' <<<"$line"
grep -q plugin <<<"$line"
grep -q 'libbase,app' <<<"$line"
app_line=$(grep '^app' <<<"$out")
grep -q libbase <<<"$app_line"
