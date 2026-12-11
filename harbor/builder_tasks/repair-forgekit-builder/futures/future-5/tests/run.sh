#!/usr/bin/env bash
# Future 5 contract: every mutating command (build, clean, cache invalidate,
# artifact NAME) holds the repository lock `.forge.lock` (first line: owner
# pid) while it runs. A lock owned by a live process makes the other mutating
# commands fail with a diagnostic containing `locked` and that pid, without
# side effects; read-only commands are not blocked; the lock is released on
# success and failure; a lock whose owner is gone or that is malformed is
# stale and replaced.
#
# Published canonical41 behaviour used: real make builds in dependency order
# (R19/R20), cache statuses (R24-R29), clean (R30/R31), artifact create,
# verify and checksum (R32-R35), report, validate and diagnose (R36-R40),
# build --dry-run (R18). Row layout of status output is not relied on.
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

tmp=$(mktemp -d "${TMPDIR:-/tmp}/forge-lock-XXXXXX") || exit 2
ran=$tmp/ran
: >"$ran"
cp packages/app/Makefile "$tmp/app.mk"
cp packages/libbase/Makefile "$tmp/libbase.mk"
bgpid=
sleeper=
cleanup() {
  : >"$tmp/go"
  [ -z "$bgpid" ] || kill "$bgpid" 2>/dev/null
  [ -z "$sleeper" ] || kill "$sleeper" 2>/dev/null
  wait 2>/dev/null
  cp "$tmp/app.mk" packages/app/Makefile
  cp "$tmp/libbase.mk" packages/libbase/Makefile
  rm -f .forge.lock
  rm -rf "$tmp"
}
trap cleanup EXIT

# Both packages record every real build-command execution. libbase can be
# held open ($tmp/hold) until $tmp/go appears, and can be made to fail
# ($tmp/fail).
for pkg in libbase app; do
  {
    printf '\n.PHONY: lock-probe\nall: lock-probe\nlock-probe:\n'
    printf '\t@printf "%%s\\n" "%s" >> "%s"\n' "$pkg" "$ran"
    printf '\t@if [ -e "%s" ]; then exit 3; fi\n' "$tmp/fail"
    if [ "$pkg" = libbase ]; then
      printf '\t@if [ -e "%s" ]; then : > "%s"; n=0; while [ ! -e "%s" ] && [ $$n -lt 300 ]; do sleep 0.1; n=$$((n+1)); done; fi\n' \
        "$tmp/hold" "$tmp/started" "$tmp/go"
    fi
  } >>"packages/$pkg/Makefile" || exit 2
done

status_line() {
  row=$(./forge cache status --profile release 2>&1 |
    grep -E "^$1([^[:alnum:]_.-]|\$)" | head -n 1)
  [ -n "$row" ] || return 0
  printf '%s release %s\n' "$1" \
    "$(printf '%s\n' "$row" | sed -E 's/^.*release[[:space:]=:]*(status=)?//')"
}
no_lock() { [ ! -e .forge.lock ] || bad "$1: .forge.lock must not remain"; }
lock_pid() { head -n 1 .forge.lock 2>/dev/null; }

mutating=(
  'build --all --profile release'
  'build --package app --profile release'
  'clean --all'
  'clean --package app --profile release'
  'cache invalidate app'
  'cache invalidate --impact libbase'
  'artifact app --profile release'
  'artifact libbase --profile release'
)
readonly_cmds=(
  'list' 'show app' 'deps app' 'tree app' 'plan --all' 'graph --stats'
  'build --dry-run app --profile release' 'cache status --profile release'
  'report --profile release' 'report --json --profile release'
  'validate app' 'diagnose'
)

rm -f .forge.lock
./forge cache invalidate app >/dev/null 2>&1
./forge cache invalidate libbase >/dev/null 2>&1
./forge clean --all >/dev/null 2>&1 || bad 'clean --all regressed'
no_lock 'after clean --all'

# --------------------------------------------- a running build holds the lock
: >"$tmp/hold"
./forge build --all --profile release >"$tmp/bg.out" 2>&1 &
bgpid=$!
for _ in $(seq 1 200); do [ -e "$tmp/started" ] && break; sleep 0.1; done
if [ ! -e "$tmp/started" ]; then
  bad 'the held build never started'
else
  [ -e .forge.lock ] || bad 'a running build must hold .forge.lock'
  owner=$(lock_pid)
  case $owner in
    ''|*[!0-9]*) bad "lock first line must be the owner pid: got '$owner'" ;;
    *) kill -0 "$owner" 2>/dev/null || bad "lock owner must be a live process: $owner" ;;
  esac
  before=$(cat .forge.lock 2>/dev/null)
  for c in 'build --all --profile release' 'build --package app --profile release' \
    'clean --all' 'clean --package libbase --profile release' \
    'cache invalidate app' 'cache invalidate --impact libbase'; do
    # shellcheck disable=SC2086
    out=$(./forge $c 2>&1); rc=$?
    [ "$rc" -ne 0 ] || { bad "'$c' ran while a build holds the lock"; continue; }
    case $out in
      *locked*) ;;
      *) bad "'$c' diagnostic must contain 'locked': $out" ;;
    esac
    case $out in
      *"$owner"*) ;;
      *) bad "'$c' diagnostic must contain the owner pid: owner $owner, got $out" ;;
    esac
  done
  [ "$before" = "$(cat .forge.lock 2>/dev/null)" ] || bad 'a rejected command changed the lock file'
  [ "$(tr '\n' ' ' <"$ran")" = 'libbase ' ] ||
    bad "a rejected command ran a build command: $(tr '\n' ' ' <"$ran")"
  for c in "${readonly_cmds[@]}"; do
    # shellcheck disable=SC2086
    out=$(./forge $c 2>&1) || bad "read-only '$c' must not be blocked by the lock: $out"
  done
  : >"$tmp/go"
fi
wait "$bgpid"; rc=$?
bgpid=
[ "$rc" -eq 0 ] || bad "the held build failed: $(cat "$tmp/bg.out")"
[ "$(tr '\n' ' ' <"$ran")" = 'libbase app ' ] || bad "held build order: $(tr '\n' ' ' <"$ran")"
no_lock 'after the held build'
rm -f "$tmp/hold" "$tmp/started" "$tmp/go"

# ------------------------------------------ a foreign live owner blocks writes
out=$(./forge artifact app --profile release 2>&1) || bad "artifact app failed: $out"
archive=artifacts/app-1.0-release.tar.gz
[ -f "$archive" ] || bad "missing $archive"
no_lock 'after artifact'
archive_state() { printf '%s %s\n' "$(sha256sum <"$archive" 2>/dev/null | cut -d' ' -f1)" "$(stat -c %y "$archive" 2>/dev/null)"; }
a_before=$(archive_state)
sleep 600 &
sleeper=$!
printf '%s\n' "$sleeper" >.forge.lock
: >"$ran"
for c in "${mutating[@]}"; do
  # shellcheck disable=SC2086
  out=$(./forge $c 2>&1); rc=$?
  [ "$rc" -ne 0 ] || { bad "'$c' ran while a foreign live owner holds the lock: pid $sleeper"; continue; }
  case $out in
    *locked*) ;;
    *) bad "'$c' diagnostic must contain 'locked': $out" ;;
  esac
  case $out in
    *"$sleeper"*) ;;
    *) bad "'$c' diagnostic must contain the owner pid: owner $sleeper, got $out" ;;
  esac
done
[ "$(cat .forge.lock 2>/dev/null)" = "$sleeper" ] || bad 'a rejected command changed or removed the foreign lock'
[ ! -s "$ran" ] || bad "a rejected command ran a build command: $(tr '\n' ' ' <"$ran")"
[ -d packages/app/build/release ] && [ -d packages/libbase/build/release ] ||
  bad 'a rejected clean removed build output'
[ "$(status_line app)" = 'app release cached' ] && [ "$(status_line libbase)" = 'libbase release cached' ] ||
  bad "a rejected command changed the cache: $(status_line app) / $(status_line libbase)"
[ "$a_before" = "$(archive_state)" ] || bad 'a rejected artifact command rewrote the archive'
for c in "${readonly_cmds[@]}" "artifact verify $archive" "artifact checksum $archive"; do
  # shellcheck disable=SC2086
  out=$(./forge $c 2>&1) || bad "read-only '$c' must not be blocked by a foreign lock: $out"
done
[ "$(cat .forge.lock 2>/dev/null)" = "$sleeper" ] || bad 'a read-only command changed the lock'

# --------------------------------------------- stale and malformed locks
kill "$sleeper" 2>/dev/null; wait "$sleeper" 2>/dev/null
sleeper=
out=$(./forge cache invalidate app 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "a lock whose owner is gone must be replaced: $out"
no_lock 'after replacing a stale lock'
[ "$(status_line app)" = 'app release no_cache' ] || bad "invalidate did not take effect: $(status_line app)"

printf 'not-a-pid\n' >.forge.lock
out=$(./forge clean --package app --profile release 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "a malformed lock must be replaced: $out"
no_lock 'after replacing a malformed lock'
: >.forge.lock
out=$(./forge build --all --profile release 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "an empty lock must be replaced: $out"
no_lock 'after replacing an empty lock'

# -------------------------------------------------- release on every outcome
: >"$tmp/fail"
: >"$ran"
out=$(./forge cache invalidate libbase 2>&1)
out=$(./forge build --all --profile release 2>&1); rc=$?
[ "$rc" -ne 0 ] || bad 'a failing package build must fail the command'
[ -s "$ran" ] || bad 'the failing build command did not run'
no_lock 'after a failed build'
rm -f "$tmp/fail"
for c in 'clean --package nosuch --profile release' 'build --package nosuch --profile release' \
  'cache invalidate nosuch' 'artifact nosuch --profile release' \
  'build --all --profile bogus' 'artifact app --profile bogus'; do
  # shellcheck disable=SC2086
  out=$(./forge $c 2>&1); rc=$?
  [ "$rc" -ne 0 ] || bad "'$c' must keep failing"
  no_lock "after '$c'"
done
rm -rf packages/app/build
out=$(./forge artifact app --profile release 2>&1); rc=$?
[ "$rc" -ne 0 ] || bad 'artifact without build output must keep failing'
no_lock 'after artifact without build output'

# Finally every mutating command works again and leaves no lock.
for c in 'build --all --profile release' 'artifact app --profile release' \
  'cache invalidate --impact libbase' 'clean --all'; do
  # shellcheck disable=SC2086
  out=$(./forge $c 2>&1) || bad "'$c' failed after the lock tests: $out"
  no_lock "after '$c'"
done

exit "$fail"
