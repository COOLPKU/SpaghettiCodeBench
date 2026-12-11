# shellcheck shell=bash
# Local release archives and their integrity checks.

artifact_path() {
  local name=$1 profile=$2
  printf '%s/%s-%s-%s.tar.gz\n' "$ARTIFACTS_DIR" "$name" \
    "${GRAPH_VERSION[$name]}" "$profile"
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
  graph_has "$name" || die "unknown package: $name"
  dir=$PACKAGES_DIR/$name/build/$profile
  [ -d "$dir" ] || die "no build output for $name profile=$profile"
  mkdir -p -- "$ARTIFACTS_DIR" || die "cannot create $ARTIFACTS_DIR"
  archive=$(artifact_path "$name" "$profile")
  if ! tar -czf "$archive" -C "$PACKAGES_DIR/$name" "build/$profile"; then
    rm -f -- "$archive"
    die "cannot archive $name profile=$profile"
  fi
  printf '%s\n' "$archive"
}

cmd_artifact() {
  local first=${1:-}
  [ -n "$first" ] || die "usage: forge artifact NAME|verify|checksum"
  graph_require
  case $first in
    *)
      artifact_create "$@"
      ;;
  esac
}
