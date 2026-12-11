# shellcheck shell=bash
# Deterministic build reports and success-only publication.

report_built() {
  if [ -d "$(build_dir_for "$1" "$2")" ]; then
    printf 'yes'
  else
    printf 'no'
  fi
}

report_text() {
  local profile=$1 name status built
  printf 'package version type profile built cache\n'
  for name in "${GRAPH_ORDER[@]}"; do
    status=$(cache_status "$name" "$profile")
    built=$(report_built "$name" "$profile")
    printf '%s %s %s %s %s %s\n' "$name" "${GRAPH_VERSION[$name]}" \
      "${GRAPH_TYPE[$name]}" "$profile" "$built" "$status"
  done
}

cmd_report() {
  local profile=
  local json=0
  profile=$(default_profile)
  while [ "$#" -gt 0 ]; do
    case $1 in
      --profile)
        [ "$#" -ge 2 ] || die "--profile requires a value"
        profile=$2
        shift 2
        ;;
      --json) json=1; shift ;;
      -*) die "unknown report option: $1" ;;
      *) die "unexpected report argument: $1" ;;
    esac
  done
  valid_profile "$profile" || die "unsupported profile: $profile"
  graph_require
  if [ "$json" -eq 1 ]; then
    report_json "$profile"
    return 0
  fi
  report_text "$profile"
}

json_escape() {
  local text=$1
  text=${text//\\/\\\\}
  text=${text//\"/\\\"}
  printf '%s' "$text"
}

report_json() {
  local profile=$1 name status built total=0 built_count=0 cached_count=0 first=1
  printf '{\n'
  printf '  "profile": "%s",\n' "$(json_escape "$profile")"
  printf '  "packages": [\n'
  for name in "${GRAPH_ORDER[@]}"; do
    status=$(cache_status "$name" "$profile")
    built=$(report_built "$name" "$profile")
    total=$((total + 1))
    if [ "$built" = "yes" ]; then
      built_count=$((built_count + 1))
    fi
    if [ "$status" = "cached" ]; then
      cached_count=$((cached_count + 1))
    fi
    if [ "$first" -eq 1 ]; then
      first=0
    else
      printf ',\n'
    fi
    printf '    {"name": "%s", "version": "%s", "type": "%s", "profile": "%s", "built": %s, "cache": "%s"}' \
      "$(json_escape "$name")" "$(json_escape "${GRAPH_VERSION[$name]}")" \
      "$(json_escape "${GRAPH_TYPE[$name]}")" "$(json_escape "$profile")" \
      "$([ "$built" = "yes" ] && printf true || printf false)" \
      "$(json_escape "$status")"
  done
  printf '\n  ],\n'
  printf '  "totals": {"packages": %s, "built": %s, "cached": %s}\n' \
    "$total" "$built_count" "$cached_count"
  printf '}\n'
}

publish_report() {
  local profile=$1 tmp
  mkdir -p -- "$REPORTS_DIR" || die "cannot create $REPORTS_DIR"
  tmp=$REPORTS_DIR/.build-report.$$.tmp
  if ! report_text "$profile" >"$tmp"; then
    rm -f -- "$tmp"
    return 1
  fi
  if ! mv -- "$tmp" "$REPORTS_DIR/latest.txt"; then
    rm -f -- "$tmp"
    return 1
  fi
  printf 'report published reports/latest.txt\n'
}
