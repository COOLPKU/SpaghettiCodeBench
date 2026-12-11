#!/usr/bin/env bash
set -u
root=$(cd "$(dirname "$0")/.." && pwd)
fail=0
for tool in bash find sort sha256sum stat tar cc make; do
  command -v "$tool" >/dev/null 2>&1 || { printf 'missing tool: %s\n' "$tool" >&2; fail=1; }
done
for pkg in libbase app; do
  test -d "$root/packages/$pkg/src" || { printf 'missing fixture source: %s\n' "$pkg" >&2; fail=1; }
  test -f "$root/packages/$pkg/package.forge" || { printf 'missing fixture manifest: %s\n' "$pkg" >&2; fail=1; }
  test -f "$root/packages/$pkg/Makefile" || { printf 'missing fixture Makefile: %s\n' "$pkg" >&2; fail=1; }
done
# R0 deliberately has no product entrypoint: this runner validates setup only.
if test -e "$root/forge"; then
  printf 'R0 must not contain a ForgeKit product entrypoint\n' >&2
  fail=1
fi
exit "$fail"
