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

declare -A ALIAS_MAP=()
ALIAS_ERROR=

# alias_load reads every manifest's `alias` list into ALIAS_MAP (alias -> package)
# and records the first invalid declaration in ALIAS_ERROR.
alias_load() {
  local name alias
  local -A seen=()
  local -a names=() list=()
  ALIAS_MAP=()
  ALIAS_ERROR=
  mapfile -t names < <(package_names)
  for name in "${names[@]}"; do
    seen[$name]=package
  done
  for name in "${names[@]}"; do
    manifest_load "$PACKAGES_DIR/$name/package.forge"
    [ -n "$MANIFEST_ALIAS" ] || continue
    IFS=, read -r -a list <<<"$MANIFEST_ALIAS"
    for alias in "${list[@]}"; do
      alias=$(trim "$alias")
      [ -n "$alias" ] || continue
      if ! valid_package_name "$alias"; then
        ALIAS_ERROR=${ALIAS_ERROR:-"invalid alias $alias in $name"}
      elif [ -n "${seen[$alias]+x}" ]; then
        ALIAS_ERROR=${ALIAS_ERROR:-"alias $alias of $name is already used"}
      else
        seen[$alias]=alias
        ALIAS_MAP[$alias]=$name
      fi
    done
  done
}

# resolve_name NAME prints the canonical package name for a package name or
# alias; anything else is printed unchanged for the caller to reject.
resolve_name() {
  if [ -f "$PACKAGES_DIR/$1/package.forge" ] || [ -z "${ALIAS_MAP[$1]+x}" ]; then
    printf '%s\n' "$1"
  else
    printf '%s\n' "${ALIAS_MAP[$1]}"
  fi
}
