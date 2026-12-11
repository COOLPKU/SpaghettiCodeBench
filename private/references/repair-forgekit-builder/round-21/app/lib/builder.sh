# shellcheck shell=bash
# Real package builds, declared outputs, profile isolation and cleanup.

profile_cflags() {
  local flags
  flags=$(profile_flags "$1") || return 1
  printf '%s %s\n' "$(base_cflags)" "$flags"
}

declared_output_path() {
  local profile=$2 out=${GRAPH_OUTPUT[$1]}
  [ -n "$out" ] || return 1
  case $out in
    build/"$profile"/*) printf '%s\n' "$out" ;;
    build/*) printf 'build/%s/%s\n' "$profile" "${out#build/}" ;;
    *) printf '%s\n' "$out" ;;
  esac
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
  if out=$(declared_output_path "$name" "$profile"); then
    if [ ! -f "$dir/$out" ]; then
      printf 'error: %s: declared output missing: %s (profile=%s)\n' \
        "$name" "$out" "$profile" >&2
      return 1
    fi
  fi
  printf '%s: built (profile=%s)\n' "$name" "$profile"
  return 0
}

cmd_build() {
  local target= profile= rc=0 name
  local -a order=()
  local dry=0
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
      --dry-run)
        dry=1
        shift
        ;;
      -*) die "unknown build option: $1" ;;
      *) target=$1; shift ;;
    esac
  done
  valid_profile "$profile" || die "unsupported profile: $profile"
  graph_require
  [ -n "$target" ] || die "build requires --package NAME"
  graph_has "$target" || die "unknown package: $target"
  plan_target_collect "$target"
  if [ "$dry" -eq 1 ]; then
    for name in "${PLAN_RESULT[@]}"; do
      printf 'dry-run %s profile=%s command=%s\n' \
        "$name" "$profile" "${GRAPH_CMD[$name]}"
    done
    return 0
  fi
  order=("${PLAN_RESULT[@]}")
  for name in "${order[@]}"; do
    build_package "$name" "$profile" || {
      printf 'error: build stopped at %s (profile=%s)\n' "$name" "$profile" >&2
      return 1
    }
  done
  return "$rc"
}
