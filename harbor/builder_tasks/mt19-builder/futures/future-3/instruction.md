# Future 3 — Bound the size of an `Accept` header

The canonical app ships weighted `Accept` handling: `parse_accept` and every
helper built on it — `media_type_quality`, `negotiate_content_type`,
`negotiate_headers`, `require_response_type`, `make_json_response`,
`success_response` and the success path of `make_validated_response`. A header
of any size is accepted and parsed in full, so a client can make every response
helper do unbounded work.

This future adds exactly one policy: an `Accept` header that exceeds fixed
bounds is rejected with `ValueError` by every one of those operations.

## Required behavior

An `Accept` header string is rejected when any of the following holds:

- `len(header) > 1024` (characters, whitespace included);
- it contains more than 16 ranges, where ranges are the entries obtained by
  splitting on commas that are outside quoted strings (a quoted parameter value
  such as `x="a,b,c"` is one range, not three);
- any single range carries more than 4 parameters, counting `q` and counting
  every `;`-separated parameter individually, duplicates included
  (`application/json; a=1; b=2; c=3; q=0.5` has 4 and is accepted,
  `application/json; a=1; b=2; c=3; d=4; q=0.5` has 5 and is rejected).

Exactly 1024 characters, exactly 16 ranges and exactly 4 parameters are
accepted. `None` and a blank header keep meaning `*/*` and are never rejected.

The policy is enforced where the header is parsed, so it applies uniformly:
`parse_accept(header)`, `media_type_quality(candidate, header)`,
`negotiate_content_type(available, header)`,
`negotiate_headers(available, {"Accept": header})` (header name matched
case-insensitively as before), `require_response_type(available, header)`,
`make_json_response(value, header)`, `success_response(value, header)` and
`make_validated_response(value, registry, name, header)` all raise
`ValueError` for an over-limit header and behave exactly as before for a
within-limit one.

`make_validated_response` keeps its canonical order: the schema is checked
first, so a value that fails the schema still returns the canonical `400`
error response even when `Accept` is over the limit (the header is never
examined for it); a valid value with an over-limit `Accept` raises
`ValueError`.

## Errors

Over-limit headers raise `ValueError`. Malformed ranges and `q` values still
raise `ValueError` as before.

## Regression scope

Only `Accept` parsing is bounded. Unchanged canonical behavior:
`parse_content_type`, `format_content_type`, `replace_content_type_parameters`
and `content_type_charset` keep accepting media types with any number of
parameters, `is_media_type_compatible` and `media_type_suffix`, request-side
helpers (`require_request_media_type`, `accepts_json`, `parse_json_request`),
`error_response`, quality/specificity/offered-order ranking and the `q`
grammar for within-limit headers.
