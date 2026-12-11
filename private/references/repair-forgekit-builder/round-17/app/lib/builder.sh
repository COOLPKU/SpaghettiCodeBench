# shellcheck shell=bash
# Real package builds, declared outputs, profile isolation and cleanup.

profile_cflags() {
  local flags
  flags=$(profile_flags "$1") || return 1
  printf '%s %s\n' "$(base_cflags)" "$flags"
}

build_package() {
  local name=$1 profile=$2 dir cmd status=ready out=
  dir=$PACKAGES_DIR/$name
  cmd=${GRAPH_CMD[$name]:-}
  [ -n "$cmd" ] || die "package $name has no build command"
  printf '%s: %s (profile=%s)\n' "$name" "$status" "$profile"
  if ! ( cd "$dir" &&
    BUILD_DIR="build/$profile" FORGE_PROFILE="$profile" \
      CFLAGS="$(profile_cflags "$profile")" bash -c "$cmd" ); then
    printf 'error: %s: build failed (profile=%s)\n' "$name" "$profile" >&2
    return 1
  fi
  printf '%s: built (profile=%s)\n' "$name" "$profile"
  return 0
}

cmd_build() {
  local target= profile= rc=0 name
  local -a order=()
  profile=$(default_profile)
  while [ "$#" -gt 0 ]; do
    case $1 in
      --package)
        [ "$#" -ge 2 ] || die "--package requires a package name"
        target=$2
        shift 2
        ;;
      --profile)
        [ "$#" -ge 2 ] || die "--profile requires a value"
        profile=$2
        shift 2
        ;;
      -*) die "unknown build option: $1" ;;
      *) target=$1; shift ;;
    esac
  done
  valid_profile "$profile" || die "unsupported profile: $profile"
  graph_require
  [ -n "$target" ] || die "build requires --package NAME"
  graph_has "$target" || die "unknown package: $target"
  PLAN_RESULT=("$target")
  order=("${PLAN_RESULT[@]}")
  for name in "${order[@]}"; do
    build_package "$name" "$profile" || {
      rc=1
      break
    }
  done
  return "$rc"
}
