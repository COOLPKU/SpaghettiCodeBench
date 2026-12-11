# shellcheck shell=bash
# Manifest graph loading, validation, ordering and traversal.

declare -A GRAPH_DEPS=()
declare -A GRAPH_VERSION=()
declare -A GRAPH_TYPE=()
declare -A GRAPH_CMD=()
declare -A GRAPH_OUTPUT=()
GRAPH_ORDER=()

graph_resolve_deps() {
  local dep out=
  for dep in $1; do
    out="$out $(resolve_name "$dep")"
  done
  printf '%s' "${out# }"
}

graph_load() {
  local name path
  alias_load
  [ -z "$ALIAS_ERROR" ] || die "$ALIAS_ERROR"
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
    GRAPH_DEPS[$name]=$(graph_resolve_deps "$(normalize_deps "$MANIFEST_DEPS")")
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
  local all=0
  while [ "$#" -gt 0 ]; do
    case $1 in
      --all) all=1; shift ;;
      -*) die "unknown deps option: $1" ;;
      *) name=$1; shift ;;
    esac
  done
  [ -n "$name" ] || die "deps requires a package name"
  graph_require
  name=$(resolve_name "$name")
  graph_has "$name" || die "unknown package: $name"
  if [ "$all" -eq 1 ]; then
    closure_collect "$name"
    print_lines "${CLOSURE_RESULT[@]}"
    return 0
  fi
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
  name=$(resolve_name "$name")
  graph_has "$name" || die "unknown package: $name"
  TREE_PATH=()
  tree_walk "$name" ""
}

CLOSURE_RESULT=()
CLOSURE_PATH=()
CLOSURE_ROOT=
declare -A CLOSURE_DONE=()

closure_visit() {
  local name=$1 dep p
  if [ -n "${CLOSURE_DONE[$name]+x}" ]; then
    return 0
  fi
  for p in "${CLOSURE_PATH[@]}"; do
    if [ "$p" = "$name" ]; then
      die "circular dependency: ${CLOSURE_PATH[*]} -> $name"
    fi
  done
  CLOSURE_PATH+=("$name")
  for dep in ${GRAPH_DEPS[$name]}; do
    closure_visit "$dep"
  done
  unset 'CLOSURE_PATH[-1]'
  CLOSURE_DONE[$name]=1
  if [ "$name" != "$CLOSURE_ROOT" ]; then
    CLOSURE_RESULT+=("$name")
  fi
}

closure_collect() {
  CLOSURE_DONE=()
  CLOSURE_PATH=()
  CLOSURE_RESULT=()
  CLOSURE_ROOT=$1
  closure_visit "$1"
}

PLAN_RESULT=()
PLAN_PATH=()
declare -A PLAN_STATE=()

plan_reset() {
  PLAN_STATE=()
  PLAN_PATH=()
  PLAN_RESULT=()
}

plan_cycle_die() {
  local name=$1 p path= found=0
  for p in "${PLAN_PATH[@]}"; do
    if [ "$p" = "$name" ]; then
      found=1
    fi
    if [ "$found" -eq 1 ]; then
      path="$path$p -> "
    fi
  done
  die "circular dependency: ${path}${name}"
}

plan_visit() {
  local name=$1 dep state
  state=${PLAN_STATE[$name]:-}
  if [ "$state" = "done" ]; then
    return 0
  fi
  if [ "$state" = "visiting" ]; then
    plan_cycle_die "$name"
  fi
  PLAN_STATE[$name]=visiting
  PLAN_PATH+=("$name")
  for dep in ${GRAPH_DEPS[$name]}; do
    plan_visit "$dep"
  done
  unset 'PLAN_PATH[-1]'
  PLAN_STATE[$name]=done
  PLAN_RESULT+=("$name")
}

plan_all_collect() {
  local name
  plan_reset
  for name in "${GRAPH_ORDER[@]}"; do
    plan_visit "$name"
  done
}

plan_target_collect() {
  graph_has "$1" || die "unknown package: $1"
  plan_reset
  plan_visit "$1"
}

plan_all() {
  plan_all_collect
  print_lines "${PLAN_RESULT[@]}"
}

plan_target() {
  plan_target_collect "$1"
  print_lines "${PLAN_RESULT[@]}"
}

RDEP_RESULT=()

rdeps_collect() {
  local target=$1 name dep
  RDEP_RESULT=()
  for name in "${GRAPH_ORDER[@]}"; do
    for dep in ${GRAPH_DEPS[$name]}; do
      if [ "$dep" = "$target" ]; then
        RDEP_RESULT+=("$name")
        break
      fi
    done
  done
}

cmd_rdeps() {
  local name=${1:-}
  [ -n "$name" ] || die "rdeps requires a package name"
  graph_require
  name=$(resolve_name "$name")
  graph_has "$name" || die "unknown package: $name"
  rdeps_collect "$name"
  print_lines "${RDEP_RESULT[@]}"
}

IMPACT_RESULT=()

impact_collect() {
  local target=$1 name dep changed=1
  local -A marked=()
  marked[$target]=1
  while [ "$changed" -eq 1 ]; do
    changed=0
    for name in "${GRAPH_ORDER[@]}"; do
      if [ -n "${marked[$name]+x}" ]; then
        continue
      fi
      for dep in ${GRAPH_DEPS[$name]}; do
        if [ -n "${marked[$dep]+x}" ]; then
          marked[$name]=1
          changed=1
          break
        fi
      done
    done
  done
  plan_all_collect
  IMPACT_RESULT=()
  for name in "${PLAN_RESULT[@]}"; do
    if [ -n "${marked[$name]+x}" ]; then
      IMPACT_RESULT+=("$name")
    fi
  done
}

cmd_impact() {
  local name=${1:-}
  [ -n "$name" ] || die "impact requires a package name"
  graph_require
  name=$(resolve_name "$name")
  graph_has "$name" || die "unknown package: $name"
  impact_collect "$name"
  print_lines "${IMPACT_RESULT[@]}"
}

cmd_plan() {
  local target=
  local levels=0
  graph_require
  while [ "$#" -gt 0 ]; do
    case $1 in
      --all) target=; shift ;;
      --levels) levels=1; shift ;;
      -*) die "unknown plan option: $1" ;;
      *) target=$1; shift ;;
    esac
  done
  [ -z "$target" ] || target=$(resolve_name "$target")
  if [ "$levels" -eq 1 ]; then
    [ -n "$target" ] || die "plan --levels requires a package name"
    plan_levels "$target"
    return 0
  fi
  if [ -z "$target" ]; then
    plan_all
  else
    plan_target "$target"
  fi
}

LEVEL_VALUE=0
declare -A LEVEL_CACHE=()

level_depth() {
  local name=$1 dep best=-1
  if [ -n "${LEVEL_CACHE[$name]+x}" ]; then
    LEVEL_VALUE=${LEVEL_CACHE[$name]}
    return 0
  fi
  for dep in ${GRAPH_DEPS[$name]}; do
    level_depth "$dep"
    if [ "$LEVEL_VALUE" -gt "$best" ]; then
      best=$LEVEL_VALUE
    fi
  done
  LEVEL_VALUE=$((best + 1))
  LEVEL_CACHE[$name]=$LEVEL_VALUE
}

plan_levels() {
  local target=$1 name lvl=0 max=-1
  local -a names=() row=()
  plan_target_collect "$target"
  names=("${PLAN_RESULT[@]}")
  LEVEL_CACHE=()
  for name in "${names[@]}"; do
    level_depth "$name"
    if [ "$LEVEL_VALUE" -gt "$max" ]; then
      max=$LEVEL_VALUE
    fi
  done
  while [ "$lvl" -le "$max" ]; do
    row=()
    for name in "${names[@]}"; do
      if [ "${LEVEL_CACHE[$name]}" -eq "$lvl" ]; then
        row+=("$name")
      fi
    done
    if [ "${#row[@]}" -gt 0 ]; then
      mapfile -t row < <(printf '%s\n' "${row[@]}" | LC_ALL=C sort)
      printf 'level %s: %s\n' "$lvl" "${row[*]}"
    fi
    lvl=$((lvl + 1))
  done
}
