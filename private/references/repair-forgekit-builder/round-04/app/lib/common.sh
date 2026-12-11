# shellcheck shell=bash
# ForgeKit repository layout, name rules and build profiles.

PACKAGES_DIR=$FORGE_ROOT/packages

die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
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
