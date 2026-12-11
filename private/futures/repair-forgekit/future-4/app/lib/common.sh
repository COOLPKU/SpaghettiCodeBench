# shellcheck shell=bash
# ForgeKit repository layout, name rules and build profiles.

PACKAGES_DIR=$FORGE_ROOT/packages
CACHE_DIR=$FORGE_ROOT/.forge_cache
PROFILES="debug release"
ARTIFACTS_DIR=$FORGE_ROOT/artifacts
REPORTS_DIR=$FORGE_ROOT/reports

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

# profile_default: the profile used when --profile is omitted. A non-empty
# FORGE_PROFILE replaces the canonical default.
profile_default() {
  if [ -n "${FORGE_PROFILE:-}" ]; then
    printf '%s\n' "$FORGE_PROFILE"
  else
    default_profile
  fi
}

# profile_from_env: FORGE_PROFILE, or empty when unset. Used by commands where
# an omitted --profile means "all profiles" or "no profile".
profile_from_env() {
  printf '%s' "${FORGE_PROFILE:-}"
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
