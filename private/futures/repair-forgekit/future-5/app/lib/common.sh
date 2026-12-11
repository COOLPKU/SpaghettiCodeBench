# shellcheck shell=bash
# ForgeKit repository layout, name rules and build profiles.

PACKAGES_DIR=$FORGE_ROOT/packages
CACHE_DIR=$FORGE_ROOT/.forge_cache
PROFILES="debug release"
ARTIFACTS_DIR=$FORGE_ROOT/artifacts
REPORTS_DIR=$FORGE_ROOT/reports
LOCK_FILE=$FORGE_ROOT/.forge.lock
FORGE_LOCK_HELD=0

die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

print_lines() {
  local line
  for line in "$@"; do
    printf '%s\n' "$line"
  done
}

valid_package_name() {
  case $1 in
    ''|.|..|*/*|*[!A-Za-z0-9._-]*) return 1 ;;
  esac
  return 0
}

require_package_dir() {
  local name=$1 dir
  valid_package_name "$name" || die "invalid package name: $name"
  dir=$PACKAGES_DIR/$name
  [ -f "$dir/package.forge" ] || die "unknown package: $name"
  printf '%s\n' "$dir"
}

package_names_raw() {
  local dir name
  if [ ! -d "$PACKAGES_DIR" ] || [ ! -r "$PACKAGES_DIR" ]; then
    die "cannot read packages directory: $PACKAGES_DIR"
  fi
  for dir in "$PACKAGES_DIR"/*/; do
    [ -f "$dir/package.forge" ] || continue
    name=${dir%/}
    printf '%s\n' "${name##*/}"
  done
}

package_names() {
  package_names_raw | LC_ALL=C sort
}

default_profile() {
  printf 'release\n'
}

profile_flags() {
  case $1 in
    debug) printf '%s' '-O0 -g' ;;
    release) printf '%s' '-O2 -DNDEBUG' ;;
    *) return 1 ;;
  esac
}

valid_profile() {
  profile_flags "$1" >/dev/null
}

base_cflags() {
  printf '%s' '-Wall -Wextra -std=c11'
}

build_dir_for() {
  printf '%s/build/%s\n' "$PACKAGES_DIR/$1" "$2"
}

# forge_lock_release removes the lock only when this process created it.
forge_lock_release() {
  if [ "$FORGE_LOCK_HELD" -eq 1 ]; then
    FORGE_LOCK_HELD=0
    rm -f -- "$LOCK_FILE"
  fi
}

# forge_lock_acquire takes the repository lock for a mutating command. A lock
# file naming a live process blocks; any other lock file is stale and replaced.
forge_lock_acquire() {
  local owner=
  [ "$FORGE_LOCK_HELD" -eq 0 ] || return 0
  if [ -e "$LOCK_FILE" ]; then
    owner=$(head -n 1 -- "$LOCK_FILE" 2>/dev/null)
    case $owner in
      ''|*[!0-9]*) owner= ;;
    esac
    if [ -n "$owner" ] && kill -0 "$owner" 2>/dev/null; then
      die "forge is locked by pid $owner"
    fi
    rm -f -- "$LOCK_FILE"
  fi
  if ! ( set -o noclobber; printf '%s\n' "$$" >"$LOCK_FILE" ) 2>/dev/null; then
    die "forge is locked by pid $(head -n 1 -- "$LOCK_FILE" 2>/dev/null)"
  fi
  FORGE_LOCK_HELD=1
  trap forge_lock_release EXIT
}
