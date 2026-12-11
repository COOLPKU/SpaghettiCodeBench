# shellcheck shell=bash
# package.forge reader: flat key=value lines, optional [package]/[build] sections.

MANIFEST_NAME=
MANIFEST_VERSION=
MANIFEST_TYPE=
MANIFEST_DEPS=
MANIFEST_CMD=
MANIFEST_OUTPUT=
MANIFEST_IGNORE=
MANIFEST_LINES=()

trim() {
  local text=$1
  text=${text#"${text%%[![:space:]]*}"}
  text=${text%"${text##*[![:space:]]}"}
  printf '%s' "$text"
}

manifest_read() {
  local raw buf= pending=0
  MANIFEST_LINES=()
  while IFS= read -r raw || [ -n "$raw" ]; do
    raw=${raw%$'\r'}
    if [ "$pending" -eq 1 ]; then
      raw=${raw#"${raw%%[![:space:]]*}"}
      buf=$buf$raw
      pending=0
    else
      buf=$raw
    fi
    if [[ $buf == *\\ ]]; then
      buf=${buf%\\}
      buf=${buf%"${buf##*[![:space:]]}"}
      buf="$buf "
      pending=1
      continue
    fi
    MANIFEST_LINES+=("$buf")
  done <"$1"
  [ "$pending" -eq 0 ] || die "parse error: unterminated continuation in $1"
}

manifest_set_global() {
  case $1 in
    name) MANIFEST_NAME=$2 ;;
    version) MANIFEST_VERSION=$2 ;;
    type) MANIFEST_TYPE=$2 ;;
    deps) MANIFEST_DEPS=$2 ;;
    command) MANIFEST_CMD=$2 ;;
    output) MANIFEST_OUTPUT=$2 ;;
    ignore) MANIFEST_IGNORE=$2 ;;
  esac
}

manifest_load() {
  local path=$1 line key value section=
  MANIFEST_NAME=
  MANIFEST_VERSION=
  MANIFEST_TYPE=
  MANIFEST_DEPS=
  MANIFEST_CMD=
  MANIFEST_OUTPUT=
  MANIFEST_IGNORE=
  [ -r "$path" ] || die "cannot read manifest: $path"
  manifest_read "$path"
  for line in "${MANIFEST_LINES[@]}"; do
    line=$(trim "$line")
    [ -n "$line" ] || continue
    case $line in
      \#*) continue ;;
    esac
    if [[ $line == \[*\] ]]; then
      section=$(trim "${line:1:${#line}-2}")
      case $section in
        package|build) ;;
        *) die "unknown manifest section: $section in $path" ;;
      esac
      continue
    fi
    case $line in
      *=*) ;;
      *) die "parse error: expected key=value in $path: $line" ;;
    esac
    key=$(trim "${line%%=*}")
    value=$(trim "${line#*=}")
    [ -n "$key" ] || die "parse error: empty key in $path"
    case $section in
      package)
        case $key in
          name) MANIFEST_NAME=$value ;;
          version) MANIFEST_VERSION=$value ;;
          type) MANIFEST_TYPE=$value ;;
          deps) MANIFEST_DEPS=$value ;;
          output) MANIFEST_OUTPUT=$value ;;
          ignore) MANIFEST_IGNORE=$value ;;
        esac
        ;;
      build)
        case $key in
          command) MANIFEST_CMD=$value ;;
          output) MANIFEST_OUTPUT=$value ;;
        esac
        ;;
      *)
        manifest_set_global "$key" "$value"
        ;;
    esac
  done
}

normalize_deps() {
  local raw=$1 part out=
  local -a parts=()
  [ -n "$raw" ] || return 0
  IFS=, read -r -a parts <<<"$raw"
  for part in "${parts[@]}"; do
    part=$(trim "$part")
    [ -n "$part" ] || continue
    out="$out $part"
  done
  printf '%s' "${out# }"
}

# ignore_patterns TEXT: prints one trimmed, non-empty pattern per line.
ignore_patterns() {
  local part
  local -a parts=()
  [ -n "$1" ] || return 0
  IFS=, read -r -a parts <<<"$1"
  for part in "${parts[@]}"; do
    part=$(trim "$part")
    [ -n "$part" ] || continue
    printf '%s\n' "$part"
  done
}

# A pattern is a glob below src/ and never contains a .. component.
ignore_pattern_valid() {
  case $1 in
    src/*) ;;
    *) return 1 ;;
  esac
  case /$1/ in
    */../*|*[[:space:]]*) return 1 ;;
  esac
  return 0
}

cmd_list() {
  local name count=0 display
  while IFS= read -r name; do
    manifest_load "$PACKAGES_DIR/$name/package.forge"
    display=${MANIFEST_NAME:-$name}
    count=$((count + 1))
    printf '%s %s %s %s\n' "$display" "$MANIFEST_VERSION" "$MANIFEST_TYPE" "$MANIFEST_DEPS"
  done < <(package_names)
  [ "$count" -gt 0 ] || die "no packages found in $PACKAGES_DIR"
}

cmd_show() {
  local name=${1:-} dir
  [ -n "$name" ] || die "show requires a package name"
  dir=$(require_package_dir "$name")
  manifest_load "$dir/package.forge"
  printf '%s %s %s %s\n' "${MANIFEST_NAME:-$name}" "$MANIFEST_VERSION" \
    "$MANIFEST_TYPE" "$MANIFEST_DEPS"
  [ -z "$MANIFEST_CMD" ] || printf 'build.command %s\n' "$MANIFEST_CMD"
  [ -z "$MANIFEST_OUTPUT" ] || printf 'build.output %s\n' "$MANIFEST_OUTPUT"
}
