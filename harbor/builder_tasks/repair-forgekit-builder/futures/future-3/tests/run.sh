#!/usr/bin/env bash
# Future 3 contract: a manifest `ignore` key lists src/ glob patterns whose
# files are excluded from that package's content digest. Every consumer of the
# digest (build cache decisions, cache status, reports, the dependency digests
# recorded for dependents) honors it; invalid patterns are rejected by every
# command that reads the manifest graph or validates a manifest.
#
# Published canonical41 behaviour used: sectioned manifests, backslash continuation
# (R2/R3), real make builds in dependency order (R19/R20), cache hits and
# invalidation by source/dependency change (R24-R26), the cache status
# vocabulary (R29: cached, stale src, stale dep NAME), clean --all (R31),
# validate and diagnose (R39/R40), report and report --json (R36/R38). The row
# layout of status output and the report vocabulary are not relied on: reports
# are only compared with earlier reports of the same repository.
set -u

fail=0
# Compact diagnostics: each distinct failure prints once as its fixed text (up to
# the first ': '), the first few with their detail.
declare -A seen_fail=()
shown_detail=0
bad() {
  local msg=$* key
  fail=1
  key=${msg%%: *}
  key=${key:0:100}
  [ -z "${seen_fail[$key]+x}" ] || return 0
  seen_fail[$key]=1
  printf 'FAIL: %s\n' "$key" >&2
  if [ "$shown_detail" -lt 5 ] && [ "$key" != "$msg" ]; then
    shown_detail=$((shown_detail + 1))
    printf '  detail: %.240s\n' "${msg#"$key"}" >&2
  fi
}

[ -x ./forge ] || { printf 'missing ./forge in %s\n' "$(pwd)" >&2; exit 2; }
[ -f packages/app/package.forge ] || { printf 'missing fixture repository\n' >&2; exit 2; }

tmp=$(mktemp -d "${TMPDIR:-/tmp}/forge-ignore-XXXXXX") || exit 2
ran=$tmp/ran
: >"$ran"
for f in app libbase; do
  cp "packages/$f/package.forge" "$tmp/$f.forge"
  cp "packages/$f/Makefile" "$tmp/$f.mk"
done
cp packages/libbase/src/base.c "$tmp/base.c"
cp packages/app/src/main.c "$tmp/main.c"
cleanup() {
  for f in app libbase; do
    cp "$tmp/$f.forge" "packages/$f/package.forge"
    cp "$tmp/$f.mk" "packages/$f/Makefile"
  done
  cp "$tmp/base.c" packages/libbase/src/base.c
  cp "$tmp/main.c" packages/app/src/main.c
  rm -rf packages/libbase/src/gen packages/libbase/src/deep packages/libbase/src/notes.log \
    packages/libbase/src/extra.h packages/app/src/scratch.tmp "$tmp"
}
trap cleanup EXIT

# Every real build-command execution is recorded outside the repository.
for pkg in libbase app; do
  printf '\n.PHONY: ign-probe\nall: ign-probe\nign-probe:\n\t@printf "%%s\\n" "%s" >> "%s"\n' \
    "$pkg" "$ran" >>"packages/$pkg/Makefile" || exit 2
done

status_line() {
  row=$(./forge cache status --profile release 2>&1 |
    grep -E "^$1([^[:alnum:]_.-]|\$)" | head -n 1)
  [ -n "$row" ] || return 0
  printf '%s release %s\n' "$1" \
    "$(printf '%s\n' "$row" | sed -E 's/^.*release[[:space:]=:]*(status=)?//')"
}
expect_status() {
  [ "$(status_line "$1")" = "$1 release $2" ] ||
    bad "$3: expected '$1 release $2', got '$(status_line "$1")'"
}
build_log() { build_out=$(./forge build --all --profile release 2>&1); build_rc=$?; got=$(tr '\n' ' ' <"$ran"); : >"$ran"; }
# set_ignore PACKAGE TEXT: rewrite the manifest (sectioned: round 2 publishes
# build.command only from [build]) with TEXT, possibly empty, inside [package].
set_ignore() {
  local type=library deps= out=build/libbase.a
  if [ "$1" = app ]; then type=executable; deps=libbase; out=build/app; fi
  { printf '[package]\nname=%s\nversion=1.0\ntype=%s\ndeps=%s\n' "$1" "$type" "$deps"
    [ -z "$2" ] || printf '%s\n' "$2"
    printf '[build]\ncommand=make\noutput=%s\n' "$out"; } >"packages/$1/package.forge"
}

set_ignore libbase ''
set_ignore app ''
./forge cache invalidate app >/dev/null 2>&1
./forge cache invalidate libbase >/dev/null 2>&1
./forge clean --all >/dev/null 2>&1 || bad 'clean --all regressed'

mkdir -p packages/libbase/src/gen packages/libbase/src/deep
printf 'generated 1\n' >packages/libbase/src/gen/stamp.txt
printf 'log 1\n' >packages/libbase/src/notes.log
printf 'log 1\n' >packages/libbase/src/deep/x.log
printf 'tmp 1\n' >packages/app/src/scratch.tmp

# ---------------------------------------------- no ignore key: all of src/ counts
build_log
[ "$build_rc" -eq 0 ] || bad "initial build failed: $build_out"
[ "$got" = 'libbase app ' ] || bad "initial build order: $got"
expect_status libbase cached 'initial build'
printf 'generated 2\n' >packages/libbase/src/gen/stamp.txt
expect_status libbase 'stale src' 'without ignore'
expect_status app 'stale dep libbase' 'without ignore'
build_log
[ "$got" = 'libbase app ' ] || bad "change without ignore must rebuild in order: $got"

# ------------------------------------------------ ignore patterns on a dependency
set_ignore libbase 'ignore=src/gen/*, \
  src/*.log'
out=$(./forge validate libbase 2>&1) || bad "validate rejected valid ignore patterns: $out"
out=$(./forge diagnose 2>&1) || bad "diagnose rejected valid ignore patterns: $out"
build_log
[ "$build_rc" -eq 0 ] || bad "build with ignore patterns failed: $build_out"
[ "$got" = 'libbase app ' ] || bad "manifest change must rebuild in order: $got"
expect_status libbase cached 'after adding ignore'
expect_status app cached 'after adding ignore'
rep_text=$(./forge report --profile release 2>&1) || bad "report failed: $rep_text"
rep_json=$(./forge report --json --profile release 2>&1) || bad "report --json failed: $rep_json"

printf 'generated 3\n' >packages/libbase/src/gen/stamp.txt
expect_status libbase cached 'ignored generated file changed'
expect_status app cached 'ignored dependency file changed'
build_log
[ "$build_rc" -eq 0 ] || bad "cached build failed: $build_out"
[ -z "$got" ] || bad "an ignored change rebuilt: $got"
[ "$(./forge report --profile release 2>&1)" = "$rep_text" ] || bad 'report changed after an ignored edit'
[ "$(./forge report --json --profile release 2>&1)" = "$rep_json" ] || bad 'report --json changed after an ignored edit'

printf 'log 2\n' >packages/libbase/src/notes.log
printf 'log 2\n' >packages/libbase/src/deep/x.log
printf 'new\n' >packages/libbase/src/gen/new.bin
rm -f packages/libbase/src/gen/stamp.txt
expect_status libbase cached 'ignored files added, removed and edited'
expect_status app cached 'ignored files added, removed and edited (dependent)'

printf '\n/* real change */\n' >>packages/libbase/src/base.c
expect_status libbase 'stale src' 'non-ignored source change'
expect_status app 'stale dep libbase' 'non-ignored dependency change'
[ "$(./forge report --profile release 2>&1)" != "$rep_text" ] || bad 'report must show the real source change'
[ "$(./forge report --json --profile release 2>&1)" != "$rep_json" ] || bad 'report --json must show the real source change'
build_log
[ "$build_rc" -eq 0 ] || bad "rebuild failed: $build_out"
[ "$got" = 'libbase app ' ] || bad "real change must rebuild in dependency order: $got"
expect_status app cached 'after the rebuild'

printf '/* header */\n' >packages/libbase/src/extra.h
expect_status libbase 'stale src' 'new non-ignored file'
build_log
[ "$got" = 'libbase app ' ] || bad "new file must rebuild in order: $got"
rm -f packages/libbase/src/extra.h
expect_status libbase 'stale src' 'removed non-ignored file'
build_log
[ "$got" = 'libbase app ' ] || bad "removed file must rebuild in order: $got"

# ------------------------------------------------ ignore patterns on a dependent
set_ignore app 'ignore=src/*.tmp'
build_log
[ "$build_rc" -eq 0 ] || bad "build after changing app manifest failed: $build_out"
[ "$got" = 'app ' ] || bad "only app may rebuild after its manifest changed: $got"
printf 'tmp 2\n' >packages/app/src/scratch.tmp
expect_status app cached 'ignored scratch file in app'
build_log
[ -z "$got" ] || bad "ignored app change rebuilt: $got"
printf '\n/* app change */\n' >>packages/app/src/main.c
expect_status app 'stale src' 'non-ignored app change'
expect_status libbase cached 'dependency of a changed dependent'
build_log
[ "$got" = 'app ' ] || bad "only app may rebuild after its own change: $got"
cp "$tmp/main.c" packages/app/src/main.c
build_log

# ---------------------------------------------------------- invalid patterns
./forge build --all --profile release >/dev/null 2>&1
: >"$ran"
for pat in 'Makefile' 'package.forge' '../x' 'src/../Makefile' '*' 'lib/*.c' '/etc/*'; do
  set_ignore libbase "ignore=$pat"
  for c in 'build --all --profile release' 'build --package libbase --profile release' \
    'cache status --profile release' 'report --profile release' \
    'report --json --profile release' 'validate libbase' 'diagnose'; do
    # shellcheck disable=SC2086
    out=$(./forge $c 2>&1); rc=$?
    [ "$rc" -ne 0 ] || { bad "'$c' accepted invalid ignore pattern '$pat'"; continue; }
    case $out in
      *"$pat"*) ;;
      *) bad "'$c' diagnostic must contain '$pat': $out" ;;
    esac
  done
  [ ! -s "$ran" ] || bad "a build command ran for invalid pattern '$pat': $(tr '\n' ' ' <"$ran")"
  : >"$ran"
done
set_ignore libbase 'ignore=src/gen/*, ../escape'
./forge build --all --profile release >/dev/null 2>&1 && bad 'a bad pattern after a good one must still be rejected'
set_ignore libbase ''
cp "$tmp/libbase.forge" packages/libbase/package.forge
out=$(./forge validate libbase 2>&1) || bad "validate regressed on a restored manifest: $out"

exit "$fail"
