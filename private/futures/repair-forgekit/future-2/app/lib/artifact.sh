# shellcheck shell=bash
# Local release archives and their integrity checks.

artifact_path() {
  local name=$1 profile=$2
  printf '%s/%s-%s-%s.tar.gz\n' "$ARTIFACTS_DIR" "$name" \
    "${GRAPH_VERSION[$name]}" "$profile"
}

artifact_write_deps() {
  local name=$1 profile=$2 dep depdir tmp line
  local -a lines=()
  for dep in ${GRAPH_DEPS[$name]}; do
    depdir=$PACKAGES_DIR/$dep
    [ -f "$depdir/package.forge" ] || die "$name depends on unknown package $dep"
    manifest_load "$depdir/package.forge"
    [ -n "$MANIFEST_VERSION" ] || die "dependency $dep has no version field"
    lines+=("$dep=$MANIFEST_VERSION")
  done
  tmp=$PACKAGES_DIR/$name/build/$profile/.deps.manifest.$$
  : >"$tmp" || die "cannot write dependency metadata for $name"
  for line in "${lines[@]}"; do
    printf '%s\n' "$line" >>"$tmp" ||
      die "cannot write dependency metadata for $name"
  done
  mv -- "$tmp" "$PACKAGES_DIR/$name/build/$profile/deps.manifest" ||
    die "cannot publish dependency metadata for $name"
}

artifact_create() {
  local name= profile= dir archive
  profile=$(default_profile)
  while [ "$#" -gt 0 ]; do
    case $1 in
      --profile)
        [ "$#" -ge 2 ] || die "--profile requires a value"
        profile=$2
        shift 2
        ;;
      -*) die "unknown artifact option: $1" ;;
      *) name=$1; shift ;;
    esac
  done
  [ -n "$name" ] || die "artifact requires a package name"
  valid_profile "$profile" || die "unsupported profile: $profile"
  name=$(resolve_name "$name")
  graph_has "$name" || die "unknown package: $name"
  dir=$PACKAGES_DIR/$name/build/$profile
  [ -d "$dir" ] || die "no build output for $name profile=$profile"
  artifact_write_deps "$name" "$profile"
  mkdir -p -- "$ARTIFACTS_DIR" || die "cannot create $ARTIFACTS_DIR"
  archive=$(artifact_path "$name" "$profile")
  if ! tar -czf "$archive" -C "$PACKAGES_DIR/$name" "build/$profile"; then
    rm -f -- "$archive"
    die "cannot archive $name profile=$profile"
  fi
  printf '%s\n' "$archive"
}

artifact_verify() {
  local path=${1:-} members
  [ -n "$path" ] || die "artifact verify requires an archive path"
  [ -f "$path" ] || die "archive not found: $path"
  [ -r "$path" ] || die "archive not readable: $path"
  members=$(tar -tzf "$path") || die "corrupt archive: $path"
  if ! printf '%s\n' "$members" | grep -Eq '^build/[^/]+/deps\.manifest$'; then
    die "archive missing deps.manifest: $path"
  fi
  if ! printf '%s\n' "$members" | grep -Eq '^build/[^/]+/$'; then
    die "archive missing build directory: $path"
  fi
  printf 'verified %s\n' "$path"
}

artifact_checksum() {
  local path=${1:-}
  [ -n "$path" ] || die "artifact checksum requires an archive path"
  [ -f "$path" ] || die "archive not found: $path"
  sha256sum -- "$path" || die "cannot checksum: $path"
}

cmd_artifact() {
  local first=${1:-}
  [ -n "$first" ] || die "usage: forge artifact NAME|verify|checksum"
  graph_require
  case $first in
    verify)
      shift
      artifact_verify "$@"
      ;;
    checksum)
      shift
      artifact_checksum "$@"
      ;;
    *)
      artifact_create "$@"
      ;;
  esac
}
