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
  profile=$(default_profile)
  while [ "$#" -gt 0 ]; do
    case $1 in
      --profile)
        [ "$#" -ge 2 ] || die "--profile requires a value"
        profile=$2
        shift 2
        ;;
      -*) die "unknown report option: $1" ;;
      *) die "unexpected report argument: $1" ;;
    esac
  done
  valid_profile "$profile" || die "unsupported profile: $profile"
  graph_require
  report_text "$profile"
}
