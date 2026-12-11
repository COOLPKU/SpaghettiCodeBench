# shellcheck shell=bash
# Manifest graph loading, validation, ordering and traversal.

declare -A GRAPH_DEPS=()
declare -A GRAPH_VERSION=()
declare -A GRAPH_TYPE=()
declare -A GRAPH_CMD=()
declare -A GRAPH_OUTPUT=()
GRAPH_ORDER=()

graph_load() {
  local name path
  GRAPH_DEPS=()
  GRAPH_VERSION=()
  GRAPH_TYPE=()
  GRAPH_CMD=()
  GRAPH_OUTPUT=()
  GRAPH_ORDER=()
  while IFS= read -r name; do
    path=$PACKAGES_DIR/$name/package.forge
    manifest_load "$path"
    [ -n "$MANIFEST_NAME" ] || die "manifest $path has no name field"
    GRAPH_VERSION[$name]=$MANIFEST_VERSION
    GRAPH_TYPE[$name]=$MANIFEST_TYPE
    GRAPH_CMD[$name]=$MANIFEST_CMD
    GRAPH_OUTPUT[$name]=$MANIFEST_OUTPUT
    GRAPH_DEPS[$name]=$(normalize_deps "$MANIFEST_DEPS")
    GRAPH_ORDER+=("$name")
  done < <(package_names)
  [ "${#GRAPH_ORDER[@]}" -gt 0 ] || die "no packages found in $PACKAGES_DIR"
}

graph_has() {
  [ -n "${GRAPH_DEPS[$1]+x}" ]
}

graph_require() {
  graph_load
  graph_validate
}

graph_validate() {
  local name dep
  for name in "${GRAPH_ORDER[@]}"; do
    for dep in ${GRAPH_DEPS[$name]}; do
      valid_package_name "$dep" || die "$name depends on invalid package name $dep"
      graph_has "$dep" || die "$name depends on unknown package $dep"
    done
  done
}

cmd_deps() {
  local name= dep
  while [ "$#" -gt 0 ]; do
    case $1 in
      -*) die "unknown deps option: $1" ;;
      *) name=$1; shift ;;
    esac
  done
  [ -n "$name" ] || die "deps requires a package name"
  graph_require
  graph_has "$name" || die "unknown package: $name"
  for dep in ${GRAPH_DEPS[$name]}; do
    printf '%s\n' "$dep"
  done
}

cmd_graph() {
  local name dep edge=0 root=0 leaf=0
  local -A has_dependent=()
  [ "${1:-}" = "--stats" ] || die "usage: forge graph --stats"
  graph_require
  for name in "${GRAPH_ORDER[@]}"; do
    if [ -z "${GRAPH_DEPS[$name]}" ]; then
      root=$((root + 1))
    fi
    for dep in ${GRAPH_DEPS[$name]}; do
      edge=$((edge + 1))
      has_dependent[$dep]=1
    done
  done
  for name in "${GRAPH_ORDER[@]}"; do
    if [ -z "${has_dependent[$name]+x}" ]; then
      leaf=$((leaf + 1))
    fi
  done
  printf 'packages %s\n' "${#GRAPH_ORDER[@]}"
  printf 'edges %s\n' "$edge"
  printf 'roots %s\n' "$root"
  printf 'leaves %s\n' "$leaf"
}

TREE_PATH=()

tree_walk() {
  local name=$1 indent=$2 dep p
  for p in "${TREE_PATH[@]}"; do
    if [ "$p" = "$name" ]; then
      die "circular dependency: ${TREE_PATH[*]} -> $name"
    fi
  done
  printf '%s%s\n' "$indent" "$name"
  TREE_PATH+=("$name")
  for dep in ${GRAPH_DEPS[$name]}; do
    tree_walk "$dep" "  $indent"
  done
  unset 'TREE_PATH[-1]'
}

cmd_tree() {
  local name=${1:-}
  [ -n "$name" ] || die "tree requires a package name"
  graph_require
  graph_has "$name" || die "unknown package: $name"
  TREE_PATH=()
  tree_walk "$name" ""
}
