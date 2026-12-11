#!/usr/bin/env bash
# Future 4 contract: FORGE_PROFILE supplies the profile of every command that
# accepts --profile when the flag is omitted. The flag always wins; an empty or
# unset variable changes nothing; an unsupported value is rejected by exactly
# the commands that would have used it.
#
# Published canonical41 behaviour used: profile directories build/<profile>
# (R17/R22), build --dry-run (R18), real builds (R19/R20), cache statuses and
# invalidation (R24-R29), clean (R30/R31), artifact names (R32), report and
# report --json (R36-R38). The default profile and the layout of status rows are
# not published, so env results are compared with explicit --profile results of
# the same repository state (stdout and exit status) and with the filesystem.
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

unset FORGE_PROFILE
cleanup() { rm -rf artifacts/app-1.0-debug.tar.gz artifacts/app-1.0-release.tar.gz; }
trap cleanup EXIT

# status_line PACKAGE PROFILE: normalise any status row layout.
status_line() {
  row=$(./forge cache status --profile "$2" 2>&1 |
    grep -E "^$1([^[:alnum:]_.-]|\$)" | head -n 1)
  [ -n "$row" ] || return 0
  printf '%s %s %s\n' "$1" "$2" \
    "$(printf '%s\n' "$row" | sed -E "s/^.*$2[[:space:]=:]*(status=)?//")"
}
has_build() { [ -d "packages/$1/build/$2" ]; }
reset_repo() {
  ./forge cache invalidate app >/dev/null 2>&1
  ./forge cache invalidate libbase >/dev/null 2>&1
  ./forge clean --all >/dev/null 2>&1 || bad 'clean --all regressed'
}
setup_both() { # explicit flags only: both profiles built and cached
  reset_repo
  ./forge build --all --profile debug >/dev/null 2>&1 || bad 'setup: debug build failed'
  ./forge build --all --profile release >/dev/null 2>&1 || bad 'setup: release build failed'
}
env_run() { # PROFILE ARGS...: run with FORGE_PROFILE set, stdout and status.
  local p=$1; shift
  FORGE_PROFILE=$p ./forge "$@" 2>/dev/null
}

reset_repo
rm -f artifacts/app-1.0-debug.tar.gz artifacts/app-1.0-release.tar.gz

# ------------------------------------------------ build selects the profile
out=$(FORGE_PROFILE=debug ./forge build --all 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "FORGE_PROFILE=debug build --all failed: $out"
for p in libbase app; do
  has_build "$p" debug || bad "FORGE_PROFILE=debug build --all must create packages/$p/build/debug"
  has_build "$p" release && bad "FORGE_PROFILE=debug build --all must not create packages/$p/build/release"
done

# Read-only commands: the environment answers like the explicit flag, and the
# explicit flag answers differ because debug is built and release is not.
reset_repo
./forge build --all --profile debug >/dev/null 2>&1 || bad 'setup: debug build failed'
for sub in 'report' 'report --json' 'cache status' 'build --dry-run app'; do
  # shellcheck disable=SC2086
  flag_debug=$(./forge $sub --profile debug 2>/dev/null); frc=$?
  # shellcheck disable=SC2086
  flag_release=$(./forge $sub --profile release 2>/dev/null)
  # shellcheck disable=SC2086
  out=$(env_run debug $sub); rc=$?
  [ "$rc" -eq "$frc" ] && [ "$out" = "$flag_debug" ] ||
    bad "FORGE_PROFILE=debug '$sub' must equal '--profile debug'"
  # shellcheck disable=SC2086
  out=$(env_run release $sub)
  [ "$out" = "$flag_release" ] || bad "FORGE_PROFILE=release '$sub' must equal '--profile release'"
  [ "$flag_debug" != "$flag_release" ] || bad "fixture: '$sub' does not depend on the profile"
  # The flag wins, and an unsupported value is not even examined then.
  # shellcheck disable=SC2086
  out=$(env_run debug $sub --profile release)
  [ "$out" = "$flag_release" ] || bad "'--profile release' must win over FORGE_PROFILE=debug for '$sub'"
  # shellcheck disable=SC2086
  out=$(env_run bogus $sub --profile debug); rc=$?
  [ "$rc" -eq "$frc" ] && [ "$out" = "$flag_debug" ] ||
    bad "'--profile debug' must not be affected by FORGE_PROFILE=bogus for '$sub'"
  # An empty variable is the same as an unset one.
  # shellcheck disable=SC2086
  unset_out=$(./forge $sub 2>/dev/null); urc=$?
  # shellcheck disable=SC2086
  out=$(env_run '' $sub); rc=$?
  [ "$rc" -eq "$urc" ] && [ "$out" = "$unset_out" ] || bad "empty FORGE_PROFILE must change nothing for '$sub'"
done
out=$(env_run debug cache status)
case $out in *release*) bad "FORGE_PROFILE=debug cache status must list only debug rows: $out" ;; esac
has_build app release && bad 'a dry-run created release output'

# ------------------------------------------ the other mutating commands
reset_repo
out=$(FORGE_PROFILE=release ./forge build --package app 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "FORGE_PROFILE=release build --package app failed: $out"
for p in libbase app; do
  has_build "$p" release || bad "FORGE_PROFILE=release build --package app must create packages/$p/build/release"
  has_build "$p" debug && bad "FORGE_PROFILE=release build --package app must not create packages/$p/build/debug"
done

setup_both
rm -f artifacts/app-1.0-debug.tar.gz artifacts/app-1.0-release.tar.gz
out=$(FORGE_PROFILE=debug ./forge artifact app 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "FORGE_PROFILE=debug artifact app failed: $out"
[ -f artifacts/app-1.0-debug.tar.gz ] || bad 'FORGE_PROFILE=debug artifact app must write app-1.0-debug.tar.gz'
[ ! -e artifacts/app-1.0-release.tar.gz ] || bad 'FORGE_PROFILE=debug artifact app wrote a release archive'
out=$(FORGE_PROFILE=release ./forge artifact app 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "FORGE_PROFILE=release artifact app failed: $out"
[ -f artifacts/app-1.0-release.tar.gz ] || bad 'FORGE_PROFILE=release artifact app must write app-1.0-release.tar.gz'
out=$(./forge artifact verify artifacts/app-1.0-debug.tar.gz 2>&1) || bad "artifact verify regressed: $out"

setup_both
out=$(FORGE_PROFILE=debug ./forge clean --package app 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "FORGE_PROFILE=debug clean --package app failed: $out"
has_build app debug && bad 'FORGE_PROFILE=debug clean --package app left the debug output'
has_build app release || bad 'FORGE_PROFILE=debug clean --package app removed the release output'
has_build libbase debug || bad 'clean --package app removed another package'

setup_both
[ "$(status_line app debug)" = 'app debug cached' ] && [ "$(status_line app release)" = 'app release cached' ] ||
  bad "precondition: both profiles cached: $(status_line app debug) / $(status_line app release)"
out=$(FORGE_PROFILE=release ./forge cache invalidate app 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "FORGE_PROFILE=release cache invalidate app failed: $out"
[ "$(status_line app release)" = 'app release no_cache' ] || bad "env invalidate must clear app release: $(status_line app release)"
[ "$(status_line app debug)" = 'app debug cached' ] || bad "env invalidate must keep app debug: $(status_line app debug)"
[ "$(status_line libbase release)" = 'libbase release cached' ] || bad "env invalidate must keep libbase release"
setup_both
out=$(FORGE_PROFILE=debug ./forge cache invalidate --impact libbase 2>&1); rc=$?
[ "$rc" -eq 0 ] || bad "FORGE_PROFILE=debug cache invalidate --impact libbase failed: $out"
for p in libbase app; do
  [ "$(status_line $p debug)" = "$p debug no_cache" ] || bad "env impact invalidate must clear $p debug: $(status_line $p debug)"
  [ "$(status_line $p release)" = "$p release cached" ] || bad "env impact invalidate must keep $p release: $(status_line $p release)"
done

# ------------------------------------------------------- unsupported value
setup_both
./forge artifact app --profile release >/dev/null 2>&1 || bad 'setup: artifact failed'
reject() { # COMMAND...
  local o r
  o=$(FORGE_PROFILE=bogus ./forge "$@" 2>&1); r=$?
  [ "$r" -ne 0 ] || { bad "FORGE_PROFILE=bogus '$*' must fail"; return; }
  case $o in *'unsupported profile'*) ;; *) bad "FORGE_PROFILE=bogus '$*' diagnostic must contain 'unsupported profile': $o" ;; esac
  case $o in *bogus*) ;; *) bad "FORGE_PROFILE=bogus '$*' diagnostic must contain the value: $o" ;; esac
}
state_before=$(find packages -path '*/build/*' -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum | sha256sum)
for c in 'build --all' 'build --package app' 'build --dry-run app' 'clean --package app' \
  'cache status' 'cache invalidate app' 'artifact app' 'report' 'report --json'; do
  # shellcheck disable=SC2086
  reject $c
done
[ "$state_before" = "$(find packages -path '*/build/*' -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum | sha256sum)" ] ||
  bad 'a command rejected for FORGE_PROFILE=bogus changed build output'
ls artifacts 2>/dev/null | grep -q bogus && bad 'a rejected artifact command wrote a bogus archive'
[ "$(status_line app release)" = 'app release cached' ] || bad "a rejected invalidate changed the cache: $(status_line app release)"
for c in 'list' 'show app' 'deps app' 'deps --all app' 'tree app' 'rdeps libbase' 'impact libbase' \
  'plan --all' 'plan app' 'graph --stats' 'validate app' 'diagnose' \
  'artifact verify artifacts/app-1.0-release.tar.gz' 'artifact checksum artifacts/app-1.0-release.tar.gz'; do
  # shellcheck disable=SC2086
  out=$(FORGE_PROFILE=bogus ./forge $c 2>&1) || bad "'$c' never uses a profile and must ignore FORGE_PROFILE=bogus: $out"
done
out=$(FORGE_PROFILE=bogus ./forge clean --all 2>&1) || bad "clean --all must ignore FORGE_PROFILE=bogus: $out"
out=$(FORGE_PROFILE=bogus ./forge build --all --profile release 2>&1) || bad "explicit --profile must override FORGE_PROFILE=bogus: $out"

exit "$fail"
