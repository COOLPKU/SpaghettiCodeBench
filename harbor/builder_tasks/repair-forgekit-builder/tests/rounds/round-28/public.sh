#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
saved=$(mktemp -d)
root="packages/cache-independent-$RANDOM"
name=${root##*/}
cp packages/app/Makefile "$saved/app.mk"
cp packages/libbase/Makefile "$saved/libbase.mk"
trap 'cp "$saved/app.mk" packages/app/Makefile; cp "$saved/libbase.mk" packages/libbase/Makefile; rm -rf "$root" "$saved"' EXIT
mkdir -p "$root"
cp -R packages/libbase/src "$root/src"
cp packages/libbase/Makefile "$root/Makefile"
printf '%s\n' '[package]' "name=$name" 'version=1.0' 'type=library' 'deps=' '[build]' 'command=make' 'output=build/libbase.a' > "$root/package.forge"
for pkg in libbase app "$name"; do
  printf '\n.PHONY: cache-probe\nall: cache-probe\ncache-probe:\n\t@printf "%%s\\n" "%s" >> "%s/builds"\n' "$pkg" "$saved" >> "packages/$pkg/Makefile"
done
./forge build --package app --profile release >/dev/null
./forge build --package "$name" --profile release >/dev/null
: > "$saved/builds"
./forge build --package app --profile release >/dev/null
test ! -s "$saved/builds"
./forge cache invalidate --impact libbase
./forge build --package "$name" --profile release >/dev/null
test ! -s "$saved/builds"
./forge build --package app --profile release >/dev/null
test "$(cat "$saved/builds")" = $'libbase\napp'
