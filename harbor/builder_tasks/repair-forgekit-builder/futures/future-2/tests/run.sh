#!/usr/bin/env bash
# Future 2 contract: a manifest `alias` list gives a package extra names. Every
# command argument that names a package, and every `deps` item, accepts an alias
# and resolves it to the canonical package name before anything else; all
# output, build directories, cache records and archives use the canonical name.
# Duplicate, colliding or malformed aliases make the graph invalid.
#
# Published canonical41 behaviour used: flat manifests (R1-R3), show/deps/tree/
# rdeps/impact/plan (R5-R16), profiles and build --dry-run (R17/R18), real make
# builds (R19/R20), cache statuses and invalidation (R24-R29), clean (R30),
# artifact create/verify and deps.manifest (R32-R34), validate and diagnose
# (R39/R40), report (R36). Alias answers are compared with the canonical-name
# answers of the same repository state (stdout and exit status), never with
# literal text; the layout of status rows is not relied on.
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

tmp=$(mktemp -d "${TMPDIR:-/tmp}/forge-alias-XXXXXX") || exit 2
ran=$tmp/ran
: >"$ran"
for f in app libbase; do
  cp "packages/$f/package.forge" "$tmp/$f.forge"
  cp "packages/$f/Makefile" "$tmp/$f.mk"
done
cleanup() {
  for f in app libbase; do
    cp "$tmp/$f.forge" "packages/$f/package.forge"
    cp "$tmp/$f.mk" "packages/$f/Makefile"
  done
  rm -rf packages/libextra "$tmp"
}
trap cleanup EXIT

for pkg in libbase app; do
  printf '\n.PHONY: alias-probe\nall: alias-probe\nalias-probe:\n\t@printf "%%s\\n" "%s" >> "%s"\n' \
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
  printf '.PHONY: alias-probe\nall: alias-probe\nalias-probe:\n'
  printf '\t@printf "%%s\\n" "libextra" >> "%s"\n' "$ran"
} >packages/libextra/Makefile

# write_manifests APP_DEPS EXTRA_DEPS LIBBASE_ALIAS EXTRA_ALIAS APP_ALIAS (alias lines may be empty).
# Sectioned manifests: round 2 publishes build.command only from [build].
write_manifests() {
  { printf '[package]\nname=libbase\nversion=1.0\ntype=library\ndeps=\n'
    [ -z "$3" ] || printf '%s\n' "$3"
    printf '[build]\ncommand=make\noutput=build/libbase.a\n'; } >packages/libbase/package.forge
  { printf '[package]\nname=libextra\nversion=1.0\ntype=library\ndeps=%s\n' "$2"
    [ -z "$4" ] || printf '%s\n' "$4"
    printf '[build]\ncommand=make\noutput=build/libextra.a\n'; } >packages/libextra/package.forge
  { printf '[package]\nname=app\nversion=1.0\ntype=executable\ndeps=%s\n' "$1"
    [ -z "$5" ] || printf '%s\n' "$5"
    printf '[build]\ncommand=make\noutput=build/app\n'; } >packages/app/package.forge
}

status_line() {
  row=$(./forge cache status --profile release 2>&1 |
    grep -E "^$1([^[:alnum:]_.-]|\$)" | head -n 1)
  [ -n "$row" ] || return 0
  printf '%s release %s\n' "$1" \
    "$(printf '%s\n' "$row" | sed -E 's/^.*release[[:space:]=:]*(status=)?//')"
}
ran_now() { tr '\n' ' ' <"$ran"; }

# Commands whose argument names a package: A=app, B=libbase (library).
read_cmds=(
  'show A' 'validate A' 'deps A' 'deps --all A' 'tree A' 'rdeps B' 'impact B'
  'plan A' 'plan --levels A' 'build --dry-run A --profile release'
)
graph_cmds=(
  'deps app' 'deps --all app' 'tree app' 'rdeps libbase' 'impact libbase'
  'plan --all' 'plan app' 'plan --levels app' 'graph --stats'
  'build --dry-run app --profile release'
  'cache status --profile release' 'report --profile release'
  'report --json --profile release' 'validate app' 'diagnose'
)
# expand CMD APPNAME BASENAME: substitute the A and B placeholders.
expand() { local c=$1; c=${c//A/$2}; c=${c//B/$3}; printf '%s' "$c"; }
# NB: 'build --dry-run A ...' contains no other capital letters.

./forge cache invalidate app >/dev/null 2>&1
./forge cache invalidate libbase >/dev/null 2>&1
./forge clean --all >/dev/null 2>&1 || bad 'clean --all regressed'

# ------------------------------------------ baseline: no aliases, canonical names
write_manifests 'libbase, libextra' 'libbase' '' '' ''
declare -A base_out=() base_rc=() canon_out=() canon_rc=()
for c in "${read_cmds[@]}" "${graph_cmds[@]}"; do
  full=$(expand "$c" app libbase)
  # shellcheck disable=SC2086
  base_out[$c]=$(./forge $full 2>/dev/null); base_rc[$c]=$?
  [ "${base_rc[$c]}" -eq 0 ] || { printf 'baseline %s failed\n' "$full" >&2; exit 2; }
done
[ "$(./forge plan --all 2>/dev/null)" = "$(printf 'libbase\nlibextra\napp')" ] ||
  { printf 'unexpected baseline plan\n' >&2; exit 2; }

# ------------------------------- aliases declared, dependencies by canonical name
write_manifests 'libbase, libextra' 'libbase' 'alias=base, lb' 'alias=extra' 'alias=main'
for c in "${read_cmds[@]}"; do
  full=$(expand "$c" app libbase)
  # shellcheck disable=SC2086
  canon_out[$c]=$(./forge $full 2>/dev/null); canon_rc[$c]=$?
  case $c in 'show A') continue ;; esac   # show prints manifest text as written
  [ "${canon_rc[$c]}" -eq "${base_rc[$c]}" ] && [ "${canon_out[$c]}" = "${base_out[$c]}" ] ||
    bad "declaring aliases must not change the answer of '$full'"
done
for names in 'main base' 'main lb'; do
  set -- $names
  for c in "${read_cmds[@]}"; do
    full=$(expand "$c" "$1" "$2")
    # shellcheck disable=SC2086
    out=$(./forge $full 2>/dev/null); rc=$?
    [ "$rc" -eq "${canon_rc[$c]}" ] || bad "'$full' exited $rc, expected ${canon_rc[$c]}"
    [ "$out" = "${canon_out[$c]}" ] || bad "'$full' must answer like the canonical name: $out"
  done
done
out=$(./forge deps extra 2>&1); [ "$out" = 'libbase' ] || bad "deps extra must resolve libextra: $out"
out=$(./forge rdeps lb 2>&1); [ "$out" = "$(./forge rdeps libbase 2>&1)" ] || bad "rdeps lb must print canonical names: $out"

# ---------------------------------------------- dependencies declared by alias
write_manifests 'lb, extra' 'base' 'alias=base, lb' 'alias=extra' 'alias=main'
for c in "${graph_cmds[@]}"; do
  # shellcheck disable=SC2086
  out=$(./forge $c 2>/dev/null); rc=$?
  [ "$rc" -eq "${base_rc[$c]}" ] || bad "alias dependencies: '$c' exited $rc, expected ${base_rc[$c]}"
  [ "$out" = "${base_out[$c]}" ] || bad "alias dependencies: '$c' differs from canonical dependencies: $out"
done
out=$(./forge deps main 2>&1); [ "$out" = "$(printf 'libbase\nlibextra')" ] ||
  bad "deps main must print canonical dependency names: $out"
for c in 'deps nosuch' 'tree nosuch' 'rdeps nosuch' 'impact nosuch' 'plan nosuch' 'show nosuch' \
  'validate nosuch' 'build --package nosuch' 'clean --package nosuch --profile release' \
  'cache invalidate nosuch' 'artifact nosuch --profile release'; do
  # shellcheck disable=SC2086
  out=$(./forge $c 2>&1); rc=$?
  [ "$rc" -ne 0 ] || bad "'$c' must fail for a name that is neither a package nor an alias"
  case $out in *nosuch*) ;; *) bad "'$c' diagnostic must name nosuch: $out" ;; esac
done

# ------------------------------------------------ mutating commands by alias
: >"$ran"
out=$(./forge build --package main --profile release 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "build --package main failed: $out"
[ "$(ran_now)" = 'libbase libextra app ' ] || bad "build --package main order: $(ran_now)"
for a in main lb base extra; do
  [ ! -e "packages/$a" ] || bad "an alias directory packages/$a was created"
done
for p in libbase libextra app; do
  [ -d "packages/$p/build/release" ] || bad "missing canonical build output for $p"
  [ "$(status_line $p)" = "$p release cached" ] || bad "$p not cached: $(status_line $p)"
done
: >"$ran"
./forge build --all --profile release >/dev/null 2>&1 || bad 'build --all failed'
[ -z "$(ran_now)" ] || bad "cached rebuild ran: $(ran_now)"

out=$(./forge cache invalidate lb --profile release 2>&1) || bad "cache invalidate lb failed: $out"
[ "$(status_line libbase)" = 'libbase release no_cache' ] || bad "invalidate lb: $(status_line libbase)"
[ "$(status_line app)" = 'app release cached' ] || bad "invalidate lb must keep app: $(status_line app)"
./forge build --all --profile release >/dev/null 2>&1 || bad 'rebuild after invalidate failed'
out=$(./forge cache invalidate --impact base --profile release 2>&1) || bad "cache invalidate --impact base failed: $out"
for p in libbase libextra app; do
  [ "$(status_line $p)" = "$p release no_cache" ] || bad "impact invalidate must clear $p: $(status_line $p)"
done
: >"$ran"
./forge build --all --profile release >/dev/null 2>&1 || bad 'rebuild after impact invalidate failed'
[ "$(ran_now)" = 'libbase libextra app ' ] || bad "rebuild after impact invalidate: $(ran_now)"

out=$(./forge clean --package main --profile release 2>&1) || bad "clean --package main failed: $out"
[ ! -d packages/app/build/release ] || bad 'clean --package main left the app build output'
[ -d packages/libbase/build/release ] || bad 'clean --package main removed another package'
[ ! -e packages/main ] || bad 'clean created an alias directory'
./forge build --all --profile release >/dev/null 2>&1 || bad 'rebuild after clean failed'

out=$(./forge artifact main --profile release 2>&1) || bad "artifact main failed: $out"
[ -f artifacts/app-1.0-release.tar.gz ] || bad 'artifact main must write the canonical archive name'
ls artifacts 2>/dev/null | grep -q '^main-' && bad 'artifact main used the alias in the archive name'
out=$(./forge artifact verify artifacts/app-1.0-release.tar.gz 2>&1) || bad "artifact verify regressed: $out"
meta=$(tar -xzOf artifacts/app-1.0-release.tar.gz build/release/deps.manifest 2>/dev/null | LC_ALL=C sort)
[ "$meta" = "$(printf 'libbase=1.0\nlibextra=1.0')" ] ||
  bad "deps.manifest must list canonical dependency names: $meta"

# -------------------------------------------- invalid alias declarations
reject_cmds=('deps app' 'plan --all' 'graph --stats' 'build --dry-run app --profile release'
  'build --all --profile release' 'cache status --profile release'
  'report --profile release' 'validate app' 'diagnose')
expect_reject() { # ALIAS_TEXT LIBBASE_ALIAS_LINE EXTRA_ALIAS_LINE
  local alias=$1 c o r
  write_manifests 'libbase, libextra' 'libbase' "$2" "$3" 'alias=main'
  for c in "${reject_cmds[@]}"; do
    # shellcheck disable=SC2086
    o=$(./forge $c 2>&1); r=$?
    [ "$r" -ne 0 ] || { bad "'$c' accepted an invalid alias declaration: $2 / $3"; continue; }
    case $o in
      *"$alias"*) ;;
      *) bad "'$c' diagnostic must contain the alias '$alias': $o" ;;
    esac
  done
}
: >"$ran"
expect_reject 'libextra' 'alias=libextra' ''
expect_reject 'libbase' 'alias=libbase' ''
expect_reject 'dup' 'alias=dup' 'alias=dup'
expect_reject 'dup' 'alias=dup, dup' ''
expect_reject 'bad/alias' 'alias=ok, bad/alias' ''
expect_reject '..' 'alias=..' ''
expect_reject 'has space' 'alias=has space' ''
expect_reject 'main' 'alias=main' ''
[ -z "$(ran_now)" ] || bad "a rejected command ran a build command: $(ran_now)"

# An unknown dependency written by neither name nor alias keeps the canonical error.
write_manifests 'zzz, libextra' 'libbase' 'alias=base' 'alias=extra' 'alias=main'
out=$(./forge deps app 2>&1); rc=$?
[ "$rc" -ne 0 ] || bad 'unknown dependency must fail'
case $out in *zzz*) ;; *) bad "unknown dependency diagnostic must name zzz: $out" ;; esac

exit "$fail"
