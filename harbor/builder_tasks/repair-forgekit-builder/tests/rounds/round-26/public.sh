#!/usr/bin/env bash
set -euo pipefail
cd "${REPOHEALTH_APP_DIR:-/app}"
command -v ./forge >/dev/null 2>&1 || { echo "missing ./forge implementation" >&2; exit 1; }
saved=$(mktemp -d)
cp packages/app/Makefile "$saved/app.mk"
cp packages/libbase/Makefile "$saved/libbase.mk"
cp packages/libbase/src/base.c "$saved/base.c"
trap 'cp "$saved/app.mk" packages/app/Makefile; cp "$saved/libbase.mk" packages/libbase/Makefile; cp "$saved/base.c" packages/libbase/src/base.c; rm -rf "$saved"' EXIT
for pkg in libbase app; do
  printf '\n.PHONY: cache-probe\nall: cache-probe\ncache-probe:\n\t@printf "%%s\\n" "%s" >> "%s/builds"\n' "$pkg" "$saved" >> "packages/$pkg/Makefile"
done
./forge build --package app --profile release >/dev/null
: > "$saved/builds"
./forge build --package app --profile release >/dev/null
test ! -s "$saved/builds"
printf '\n/* dependency change */\n' >> packages/libbase/src/base.c
./forge build --package app --profile release >/dev/null
test "$(cat "$saved/builds")" = $'libbase\napp'
