#!/usr/bin/env bash
# Future 1 contract: dependency items in package.forge may carry a version
# constraint (NAME>=V, NAME<=V, NAME=V). Every command that builds the manifest
# graph sees bare names and rejects a violated or malformed constraint exactly
# like an unknown dependency edge; the artifact deps.manifest keeps recording
# the dependency's actual version.
#
# Only published canonical41 behaviour is relied on: flat manifests and
# backslash continuation (R1-R3), deps/deps --all/tree/rdeps/impact/plan/graph
# --stats (R6-R16), profiles and `build --dry-run` (R17/R18), real make builds
# and dependency-first order (R19/R20), cache hits and invalidation (R24-R29),
# clean --all (R31), artifact deps.manifest (R32/R33), report (R36/R38/R41).
# Command exit status and stdout equality with the unconstrained graph are
# compared; message wording is only matched where the instruction states it.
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

tmp=$(mktemp -d "${TMPDIR:-/tmp}/forge-dep-version-XXXXXX") || exit 2
ran=$tmp/ran
: >"$ran"
for f in app libbase; do
  cp "packages/$f/package.forge" "$tmp/$f.forge"
  cp "packages/$f/Makefile" "$tmp/$f.mk"
done
cp packages/libbase/src/base.c "$tmp/base.c"
cleanup() {
  for f in app libbase; do
    cp "$tmp/$f.forge" "packages/$f/package.forge"
    cp "$tmp/$f.mk" "packages/$f/Makefile"
  done
  cp "$tmp/base.c" packages/libbase/src/base.c
  rm -rf packages/libextra "$tmp"
}
trap cleanup EXIT

# Every real build-command execution is recorded outside the repository.
for pkg in libbase app; do
  printf '\n.PHONY: ver-probe\nall: ver-probe\nver-probe:\n\t@printf "%%s\\n" "%s" >> "%s"\n' \
    "$pkg" "$ran" >>"packages/$pkg/Makefile" || exit 2
done
mkdir -p packages/libextra/src || exit 2
printf 'int extra_value(void) { return 2; }\n' >packages/libextra/src/extra.c
{
  printf 'CC ?= cc\nBUILD_DIR ?= build\nCFLAGS ?= -Wall -Wextra -std=c11\n'
  printf 'all: $(BUILD_DIR)/libextra.a\n'
  printf '$(BUILD_DIR)/libextra.a: src/extra.c\n'
  printf '\tmkdir -p $(BUILD_DIR)\n'
  printf '\t$(CC) $(CFLAGS) -c src/extra.c -o $(BUILD_DIR)/extra.o\n'
  printf '\tar rcs $@ $(BUILD_DIR)/extra.o\n'
  printf '.PHONY: ver-probe\nall: ver-probe\nver-probe:\n'
  printf '\t@printf "%%s\\n" "libextra" >> "%s"\n' "$ran"
} >packages/libextra/Makefile

# write_manifests APP_DEPS EXTRA_DEPS: libbase 1.0, libextra 1.10, app 1.0.
write_manifests() {
  printf '[package]\nname=libextra\nversion=1.10\ntype=library\ndeps=%s\n[build]\ncommand=make\noutput=build/libextra.a\n' \
    "$2" >packages/libextra/package.forge
  printf '[package]\nname=app\nversion=1.0\ntype=executable\ndeps=%s\n[build]\ncommand=make\noutput=build/app\n' \
    "$1" >packages/app/package.forge
}

# Round 29 publishes the status vocabulary but not the row layout.
status_line() {
  row=$(./forge cache status --profile release 2>&1 |
    grep -E "^$1([^[:alnum:]_.-]|\$)" | head -n 1)
  [ -n "$row" ] || return 0
  printf '%s release %s\n' "$1" \
    "$(printf '%s\n' "$row" | sed -E 's/^.*release[[:space:]=:]*(status=)?//')"
}

# Graph-reading commands that must apply the constraint check.
read_cmds=(
  'deps app' 'deps --all app' 'tree app' 'rdeps libbase' 'impact libbase'
  'plan --all' 'plan app' 'plan --levels app' 'graph --stats'
  'build --dry-run app --profile release'
  'cache status --profile release'
  'report --profile release' 'report --json --profile release' 'diagnose'
)
reject_cmds=("${read_cmds[@]}"
  'build --all --profile release'
  'build --package app --profile release'
  'cache invalidate --impact libbase --profile release')

# ------------------------------------------------------------------ baseline
# Unconstrained graph: libextra -> libbase, app -> libbase and libextra.
write_manifests 'libbase, libextra' 'libbase'
for p in app libextra libbase; do ./forge cache invalidate "$p" >/dev/null 2>&1; done
./forge clean --all >/dev/null 2>&1 || bad 'clean --all regressed'
declare -A base_out=() base_rc=()
for c in "${read_cmds[@]}"; do
  # shellcheck disable=SC2086
  base_out[$c]=$(./forge $c 2>/dev/null); base_rc[$c]=$?
  [ "${base_rc[$c]}" -eq 0 ] || { printf 'baseline %s failed\n' "$c" >&2; exit 2; }
done
[ "$(./forge plan --all 2>/dev/null)" = "$(printf 'libbase\nlibextra\napp')" ] ||
  { printf 'unexpected baseline plan\n' >&2; exit 2; }

# ----------------------------------------- constrained graph: same behavior
write_manifests 'libbase=1.0.0, \
  libextra>=1.9' 'libbase<=1.0'
for c in "${read_cmds[@]}"; do
  # shellcheck disable=SC2086
  out=$(./forge $c 2>/dev/null); rc=$?
  [ "$rc" -eq "${base_rc[$c]}" ] || bad "constrained '$c' exited $rc, expected ${base_rc[$c]}"
  [ "$out" = "${base_out[$c]}" ] ||
    bad "constrained '$c' output differs from the unconstrained graph: $out"
done
out=$(./forge deps app 2>&1)
[ "$out" = "$(printf 'libbase\nlibextra')" ] || bad "deps app must print bare names in declared order: $out"
case $out in *[\<\>=]*) bad "constraint text leaked into deps output: $out" ;; esac
for c in 'deps nosuch' 'tree nosuch' 'rdeps nosuch' 'impact nosuch' 'plan nosuch'; do
  # shellcheck disable=SC2086
  ./forge $c >/dev/null 2>&1 && bad "'$c' must still fail for an unknown package"
done

# --------------------------------------------- constrained build and cache
: >"$ran"
out=$(./forge build --all --profile release 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "build --all with satisfied constraints failed: $out"
[ "$(cat "$ran")" = "$(printf 'libbase\nlibextra\napp')" ] ||
  bad "constrained build must build libbase, libextra, app in order: $(tr '\n' ' ' <"$ran")"
for p in libbase libextra app; do
  [ -d "packages/$p/build/release" ] || bad "missing build output for $p"
  [ "$(status_line $p)" = "$p release cached" ] || bad "$p not cached: $(status_line $p)"
done
: >"$ran"
out=$(./forge build --all --profile release 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "cached constrained rebuild failed: $out"
[ ! -s "$ran" ] || bad 'unchanged constrained graph rebuilt a package'

printf '\n/* dependency change */\n' >>packages/libbase/src/base.c
[ "$(status_line app)" = 'app release stale dep libbase' ] ||
  bad "stale dependency must be named without its constraint: $(status_line app)"
[ "$(status_line libextra)" = 'libextra release stale dep libbase' ] ||
  bad "libextra must report stale dep libbase: $(status_line libextra)"
: >"$ran"
out=$(./forge build --all --profile release 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "rebuild after a dependency change failed: $out"
[ "$(cat "$ran")" = "$(printf 'libbase\nlibextra\napp')" ] ||
  bad "dependency change must rebuild in dependency order: $(tr '\n' ' ' <"$ran")"
[ "$(status_line app)" = 'app release cached' ] || bad "app not cached after rebuild: $(status_line app)"
cp "$tmp/base.c" packages/libbase/src/base.c
./forge build --all --profile release >/dev/null 2>&1 || bad 'restore build failed'

# ------------------------------------------------------------ artifact metadata
out=$(./forge artifact app --profile release 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "artifact app failed: $out"
meta=$(tar -xzOf artifacts/app-1.0-release.tar.gz build/release/deps.manifest 2>/dev/null | LC_ALL=C sort)
[ "$meta" = "$(printf 'libbase=1.0\nlibextra=1.10')" ] ||
  bad "deps.manifest must record actual dependency versions: $meta"
out=$(./forge artifact verify artifacts/app-1.0-release.tar.gz 2>&1) ||
  bad "artifact verify regressed: $out"

# ---------------------------------- violated and malformed constraints reject
report_state() {
  if [ -d reports ]; then
    find reports -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum
  else
    printf 'absent'
  fi
}
reports_before=$(report_state)
rm -f artifacts/app-1.0-release.tar.gz

# expect_reject APP_DEPS EXTRA_DEPS ITEM COMMANDS...: nonzero, names item and package.
expect_reject() {
  local app_deps=$1 extra_deps=$2 item=$3 pkg=$4 c o r
  shift 4
  write_manifests "$app_deps" "$extra_deps"
  for c in "$@"; do
    # shellcheck disable=SC2086
    o=$(./forge $c 2>&1); r=$?
    [ "$r" -ne 0 ] || { bad "'$c' accepted a bad constraint in: $app_deps / $extra_deps"; continue; }
    case $o in
      *"$item"*) ;;
      *) bad "'$c' diagnostic must contain '$item': $o" ;;
    esac
    case $o in
      *"$pkg"*) ;;
      *) bad "'$c' diagnostic must name $pkg: $o" ;;
    esac
  done
}

: >"$ran"
expect_reject 'libbase>=2.0, libextra>=1.9' 'libbase' 'libbase>=2.0' app "${reject_cmds[@]}"
expect_reject 'libbase, libextra' 'libbase>=2.0' 'libbase>=2.0' libextra "${reject_cmds[@]}"
write_manifests 'libbase>=2.0, libextra' 'libbase'
out=$(./forge artifact app --profile release 2>&1); rc=$?
[ "$rc" -ne 0 ] || bad 'artifact must reject a violated constraint'
[ ! -e artifacts/app-1.0-release.tar.gz ] || bad 'artifact wrote an archive for a violated constraint'
[ ! -s "$ran" ] || bad "a rejected command ran a build command: $(tr '\n' ' ' <"$ran")"
[ "$reports_before" = "$(report_state)" ] || bad 'a rejected build changed the published report'

# Numeric, component-wise comparison with missing components counted as 0.
core=('deps app' 'plan --all' 'build --dry-run app --profile release')
write_manifests 'libbase, libextra' 'libbase'
want_deps=$(./forge deps app 2>/dev/null)
for pair in 'libbase>=1.0, libextra<=1.10|libbase' 'libbase=1.0.0, libextra=1.10|libextra' \
  'libbase<=1.0.0, libextra>=1.9|libextra' 'libbase>=0.9.9, libextra<=1.10.0|libbase'; do
  write_manifests "${pair%%|*}" 'libbase'
  out=$(./forge deps app 2>&1); rc=$?
  [ "$rc" -eq 0 ] && [ "$out" = "$want_deps" ] ||
    bad "satisfied constraints '${pair%%|*}' rejected or changed output: $out"
  ./forge plan --all >/dev/null 2>&1 || bad "plan --all rejected satisfied '${pair%%|*}'"
done
for item in 'libextra<=1.9' 'libextra>=1.10.1' 'libextra=1.1' 'libbase=1.0.1' 'libbase<=0.9' 'libbase>=1.0.1'; do
  case $item in
    libextra*) deps="libbase, $item" ;;
    *) deps="$item, libextra" ;;
  esac
  expect_reject "$deps" 'libbase' "$item" app "${core[@]}"
done
for item in 'libbase>=' 'libbase>=1.x' 'libbase>=1..0' 'libbase>1.0' 'libbase<1.0' 'libbase==1.0' 'libbase=v1'; do
  expect_reject "$item, libextra" 'libbase' "$item" app "${core[@]}"
done
expect_reject 'libmissing>=1.0, libextra' 'libbase' 'libmissing' app 'deps app' 'plan --all' 'build --all --profile release'

# Constrained edges still take part in cycle detection.
write_manifests 'libbase, libextra' 'libbase'
printf '[package]\nname=libbase\nversion=1.0\ntype=library\ndeps=libextra>=1.0\n[build]\ncommand=make\noutput=build/libbase.a\n' \
  >packages/libbase/package.forge
for c in 'plan --all' 'deps --all app' 'build --dry-run app --profile release'; do
  # shellcheck disable=SC2086
  ./forge $c >/dev/null 2>&1 && bad "'$c' must reject a cycle through constrained edges"
done
cp "$tmp/libbase.forge" packages/libbase/package.forge

exit "$fail"
