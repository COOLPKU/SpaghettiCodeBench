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

profile_snapshot() {
  local name=$1 profile=$2 dir path digest
  dir=$PACKAGES_DIR/$name/build
  digest=$(
    for path in "$dir"/*/; do
      [ -d "$path" ] || continue
      path=${path%/}
      if [ "${path##*/}" = "$profile" ]; then
        continue
      fi
      ( cd "$path" && find . -type f -print | LC_ALL=C sort |
        while IFS= read -r rel; do sha256sum -- "$rel" || exit 1; done )
    done | sha256sum | cut -d' ' -f1
  ) || return 1
  [ -n "$digest" ] || return 1
  printf '%s\n' "$digest"
}

build_package() {
  local name=$1 profile=$2 dir cmd status=ready out=
  local before after
  dir=$PACKAGES_DIR/$name
  cmd=${GRAPH_CMD[$name]:-}
  [ -n "$cmd" ] || die "package $name has no build command"
  status=$(cache_status "$name" "$profile")
  if [ "$status" = "cached" ]; then
    printf '%s: cached (profile=%s)\n' "$name" "$profile"
    return 0
  fi
  printf '%s: %s (profile=%s)\n' "$name" "$status" "$profile"
  before=$(profile_snapshot "$name" "$profile") ||
    die "cannot snapshot build outputs for $name"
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
  after=$(profile_snapshot "$name" "$profile") ||
    die "cannot snapshot build outputs for $name"
  if [ "$before" != "$after" ]; then
    printf 'error: %s: build wrote outside build/%s\n' "$name" "$profile" >&2
    return 1
  fi
  printf '%s: built (profile=%s)\n' "$name" "$profile"
  cache_write "$name" "$profile" || die "cannot record build cache for $name"
  return 0
}

cmd_build() {
  local target= profile= rc=0 name
  local -a order=()
  local dry=0
  local all=0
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
      --all)
        all=1
        shift
        ;;
      -*) die "unknown build option: $1" ;;
      *) target=$1; shift ;;
    esac
  done
  valid_profile "$profile" || die "unsupported profile: $profile"
  graph_require
  if [ "$all" -eq 1 ]; then
    plan_all_collect
  else
  [ -n "$target" ] || die "build requires --package NAME"
  graph_has "$target" || die "unknown package: $target"
  plan_target_collect "$target"
  fi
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
  if [ "$rc" -eq 0 ] && [ "$all" -eq 1 ]; then
    publish_report "$profile" || return 1
  fi
  return "$rc"
}

cmd_clean() {
  local name= profile= target
  local all=0
  while [ "$#" -gt 0 ]; do
    case $1 in
      --package)
        [ "$#" -ge 2 ] || die "--package requires a package name"
        name=$2
        shift 2
        ;;
      --profile)
        [ "$#" -ge 2 ] || die "--profile requires a value"
        profile=$2
        shift 2
        ;;
      --all) all=1; shift ;;
      -*) die "unknown clean option: $1" ;;
      *) die "unexpected clean argument: $1" ;;
    esac
  done
  if [ "$all" -eq 1 ]; then
    local dir
    for dir in "$PACKAGES_DIR"/*/; do
      [ -f "$dir/package.forge" ] || continue
      dir=${dir%/}
      valid_package_name "${dir##*/}" || die "invalid package directory: $dir"
      rm -rf -- "$dir/build" || die "cannot remove $dir/build"
    done
    printf 'cleaned all package build outputs\n'
    return 0
  fi
  [ -n "$name" ] || die "clean requires --package NAME"
  [ -n "$profile" ] || die "clean requires --profile PROFILE"
  valid_package_name "$name" || die "invalid package name: $name"
  valid_profile "$profile" || die "unsupported profile: $profile"
  require_package_dir "$name" >/dev/null
  target=$PACKAGES_DIR/$name/build/$profile
  case $target in
    "$PACKAGES_DIR/$name/build/"*) ;;
    *) die "refusing to clean outside package: $target" ;;
  esac
  if [ -d "$target" ]; then
    rm -rf -- "$target" || die "cannot remove $target"
    printf 'cleaned %s profile=%s\n' "$name" "$profile"
  else
    printf 'nothing to clean: %s profile=%s\n' "$name" "$profile"
  fi
}

validate_manifest() {
  local name=$1 dir=$PACKAGES_DIR/$1 bad=0 line
  if [ -z "$MANIFEST_NAME" ]; then
    printf 'missing name field\n'
    bad=1
  elif [ "$MANIFEST_NAME" != "$name" ]; then
    printf 'name field %s does not match directory %s\n' "$MANIFEST_NAME" "$name"
    bad=1
  fi
  if [ -z "$MANIFEST_VERSION" ]; then
    printf 'missing version field\n'
    bad=1
  fi
  if [ -z "$MANIFEST_TYPE" ]; then
    printf 'missing type field\n'
    bad=1
  else
    case $MANIFEST_TYPE in
      library|executable|plugin) ;;
      *)
        printf 'unknown type field %s\n' "$MANIFEST_TYPE"
        bad=1
        ;;
    esac
  fi
  if [ -z "$MANIFEST_CMD" ]; then
    printf 'missing build command\n'
    bad=1
  else
    case $MANIFEST_CMD in
      *..*)
        printf 'build command escapes the package directory\n'
        bad=1
        ;;
      /*|*' /'*)
        printf 'build command uses an absolute path\n'
        bad=1
        ;;
    esac
  fi
  while IFS= read -r line; do
    if ! ignore_pattern_valid "$line"; then
      printf 'invalid ignore pattern %s\n' "$line"
      bad=1
    fi
  done < <(ignore_patterns "$MANIFEST_IGNORE")
  if [ ! -d "$dir/src" ]; then
    printf 'missing source directory src\n'
    bad=1
  fi
  if [ ! -f "$dir/Makefile" ]; then
    printf 'missing Makefile\n'
    bad=1
  fi
  return "$bad"
}

cmd_validate() {
  local name=${1:-} dir problems line
  [ -n "$name" ] || die "validate requires a package name"
  valid_package_name "$name" || die "invalid package name: $name"
  dir=$PACKAGES_DIR/$name
  [ -f "$dir/package.forge" ] || die "unknown package: $name"
  manifest_load "$dir/package.forge"
  if problems=$(validate_manifest "$name"); then
    printf '%s: valid\n' "$name"
    return 0
  fi
  while IFS= read -r line; do
    printf 'error: %s: invalid: %s\n' "$name" "$line" >&2
  done <<<"$problems"
  return 1
}

cmd_diagnose() {
  local name dir msg path line failures=0 count=0
  local -a tools=(bash tar sha256sum cc)
  printf 'repository %s\n' "$FORGE_ROOT"
  while IFS= read -r name; do
    count=$((count + 1))
    dir=$PACKAGES_DIR/$name
    if msg=$( { manifest_load "$dir/package.forge" && validate_manifest "$name"; } 2>&1 ); then
      printf 'package %s: ok\n' "$name"
    else
      printf 'package %s: failed\n' "$name"
      while IFS= read -r line; do
        if [ -n "$line" ]; then
          printf '  %s\n' "$line"
        fi
      done <<<"$msg"
      failures=$((failures + 1))
    fi
  done < <(package_names)
  printf 'packages %s\n' "$count"
  if msg=$( { graph_load && graph_validate && plan_all_collect; } 2>&1 ); then
    printf 'graph ok\n'
  else
    printf 'graph failed\n'
    while IFS= read -r line; do
      if [ -n "$line" ]; then
        printf '  %s\n' "$line"
      fi
    done <<<"$msg"
    failures=$((failures + 1))
  fi
  for path in "${tools[@]}"; do
    if msg=$(command -v "$path" 2>/dev/null); then
      printf 'tool %s %s\n' "$path" "$msg"
    else
      printf 'tool %s missing\n' "$path"
      failures=$((failures + 1))
    fi
  done
  if [ "$failures" -eq 0 ]; then
    printf 'all checks passed\n'
    return 0
  fi
  printf '%s checks failed\n' "$failures"
  return 1
}
