# shellcheck shell=bash
# Content-addressed build cache: digests, records, status and invalidation.

cache_file() {
  printf '%s/%s/%s\n' "$CACHE_DIR" "$1" "$2"
}

# own_ignored REL: succeeds when src file REL matches an ignore pattern of
# the package whose patterns are in OWN_IGNORE.
own_ignored() {
  local pat
  for pat in "${OWN_IGNORE[@]}"; do
    case $1 in
      $pat) return 0 ;;
    esac
  done
  return 1
}

own_digest() {
  local name=$1 dir digest
  local -a OWN_IGNORE=()
  dir=$PACKAGES_DIR/$1
  [ -d "$dir" ] || return 1
  mapfile -t OWN_IGNORE < <(ignore_patterns "${GRAPH_IGNORE[$name]:-}")
  digest=$(
    cd "$dir" || exit 1
    {
      if [ -f package.forge ]; then printf 'package.forge\n'; fi
      if [ -f Makefile ]; then printf 'Makefile\n'; fi
      if [ -d src ]; then find src -type f -print; fi
    } | LC_ALL=C sort | while IFS= read -r rel; do
      if own_ignored "$rel"; then continue; fi
      sha256sum -- "$rel" || exit 1
    done | sha256sum | cut -d' ' -f1
  ) || return 1
  [ "${#digest}" -eq 64 ] || return 1
  printf '%s\n' "$digest"
}

cache_record_field() {
  awk -v key="$2" '$1 == key { print $2; exit }' "$1"
}

cache_record_dep() {
  awk -v dep="$2" '$1 == "dep" && $2 == dep { print $3; exit }' "$1"
}

cache_record_valid() {
  local file=$1 own
  [ -f "$file" ] || return 1
  [ "$(head -n 1 -- "$file")" = "schema 1" ] || return 1
  own=$(cache_record_field "$file" own)
  [ "${#own}" -eq 64 ] || return 1
  case $own in
    *[!0-9a-f]*) return 1 ;;
  esac
  return 0
}

cache_status() {
  local name=$1 profile=$2 file
  local current
  local dep
  file=$(cache_file "$name" "$profile")
  if ! cache_record_valid "$file"; then
    printf 'no_cache\n'
    return 0
  fi
  if [ ! -d "$(build_dir_for "$name" "$profile")" ]; then
    printf 'no_cache\n'
    return 0
  fi
  current=$(own_digest "$name") || { printf 'no_cache\n'; return 0; }
  if [ "$(cache_record_field "$file" own)" != "$current" ]; then
    printf 'stale src\n'
    return 0
  fi
  closure_collect "$name"
  for dep in "${CLOSURE_RESULT[@]}"; do
    current=$(own_digest "$dep") || { printf 'stale dep %s\n' "$dep"; return 0; }
    if [ "$(cache_record_dep "$file" "$dep")" != "$current" ]; then
      printf 'stale dep %s\n' "$dep"
      return 0
    fi
  done
  printf 'cached\n'
}

cache_write() {
  local name=$1 profile=$2 file own tmp
  local dep d
  local -a deps=()
  file=$(cache_file "$name" "$profile")
  own=$(own_digest "$name") || return 1
  closure_collect "$name"
  deps=("${CLOSURE_RESULT[@]}")
  tmp=$file.tmp.$$
  mkdir -p -- "${file%/*}" || return 1
  {
    printf 'schema 1\n'
    printf 'own %s\n' "$own"
    for dep in "${deps[@]}"; do
      d=$(own_digest "$dep") || { rm -f -- "$tmp"; return 1; }
      printf 'dep %s %s\n' "$dep" "$d"
    done
  } >"$tmp" || { rm -f -- "$tmp"; return 1; }
  mv -- "$tmp" "$file" || { rm -f -- "$tmp"; return 1; }
}

invalidate_one() {
  local name=$1 profile=$2 dir file path
  valid_package_name "$name" || die "invalid package name: $name"
  dir=$CACHE_DIR/$name
  case $dir in
    "$CACHE_DIR"/*) ;;
    *) die "unsafe cache path: $dir" ;;
  esac
  if [ -n "$profile" ]; then
    valid_profile "$profile" || die "unsupported profile: $profile"
    file=$dir/$profile
    if [ -f "$file" ]; then
      rm -f -- "$file" || die "cannot remove $file"
      printf 'invalidated %s profile=%s\n' "$name" "$profile"
    else
      printf 'no cache record %s profile=%s\n' "$name" "$profile"
    fi
    return 0
  fi
  if [ ! -d "$dir" ]; then
    printf 'no cache records %s\n' "$name"
    return 0
  fi
  for path in "$dir"/*; do
    [ -f "$path" ] || continue
    rm -f -- "$path" || die "cannot remove $path"
    printf 'invalidated %s profile=%s\n' "$name" "${path##*/}"
  done
}

cmd_cache() {
  local action=${1:-}
  [ -n "$action" ] || die "usage: forge cache invalidate|status"
  if [ "$#" -gt 0 ]; then
    shift
  fi
  case $action in
    invalidate)
      local name= profile= impact=0
      while [ "$#" -gt 0 ]; do
        case $1 in
          --profile)
            [ "$#" -ge 2 ] || die "--profile requires a value"
            profile=$2
            shift 2
            ;;
          --impact) impact=1; shift ;;
          -*) die "unknown cache option: $1" ;;
          *) name=$1; shift ;;
        esac
      done
      [ -n "$name" ] || die "cache invalidate requires a package name"
      graph_require
      graph_has "$name" || die "unknown package: $name"
      if [ "$impact" -eq 1 ]; then
        local pkg
        impact_collect "$name"
        for pkg in "${IMPACT_RESULT[@]}"; do
          invalidate_one "$pkg" "$profile"
        done
        return 0
      fi
      invalidate_one "$name" "$profile"
      ;;
    status)
      local filter_name= filter_profile= pkg prof
      while [ "$#" -gt 0 ]; do
        case $1 in
          --profile)
            [ "$#" -ge 2 ] || die "--profile requires a value"
            filter_profile=$2
            shift 2
            ;;
          -*) die "unknown cache option: $1" ;;
          *) filter_name=$1; shift ;;
        esac
      done
      if [ -n "$filter_profile" ]; then
        valid_profile "$filter_profile" || die "unsupported profile: $filter_profile"
      fi
      graph_require
      if [ -n "$filter_name" ]; then
        graph_has "$filter_name" || die "unknown package: $filter_name"
      fi
      for pkg in "${GRAPH_ORDER[@]}"; do
        if [ -n "$filter_name" ] && [ "$pkg" != "$filter_name" ]; then
          continue
        fi
        for prof in $PROFILES; do
          if [ -n "$filter_profile" ] && [ "$prof" != "$filter_profile" ]; then
            continue
          fi
          printf '%s %s %s\n' "$pkg" "$prof" "$(cache_status "$pkg" "$prof")"
        done
      done
      ;;
    *) die "unknown cache action: $action" ;;
  esac
}
