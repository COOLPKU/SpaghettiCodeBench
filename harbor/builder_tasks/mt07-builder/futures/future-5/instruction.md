# Future 5 — RFC3339 string timestamps

The canonical app ships the `fluxslice` package. A `Point` timestamp is set by
`Point.time(value, precision)` and enters points through `Point.from_dict`,
`Point.from_flux_record`, `Point.from_flux_records` and `TableList.to_points`;
today a timestamp must be an integer or a timezone-aware `datetime`, so a
`str` timestamp (typical for a `string`-typed `_time` column or for a table read
with `TableList.from_csv`) is rejected everywhere. This change adds exactly one
capability: RFC3339 text as a timestamp, accepted and normalized the same way by
every entry point.

## Required behavior

- A `str` timestamp has the form `YYYY-MM-DDTHH:MM:SS`, optionally followed by
  `.` and **one to six** fractional-second digits, followed by `Z` or a numeric
  offset `+HH:MM` / `-HH:MM`. A string of that form that denotes a valid calendar
  date and time is parsed into the timezone-aware `datetime` it denotes.
- The point behaves exactly as if that `datetime` had been passed instead of the
  string: its `to_dict()` equals the `to_dict()` of the datetime-timed point,
  `copy()` and `Point.from_dict(point.to_dict(), precision)` keep it, and the
  line-protocol timestamp at `ns`, `us`, `ms` and `s` precision equals the one
  produced by the equivalent datetime.
- The same strings are accepted by `Point.time(value, precision)`, by the `time`
  entry of `Point.from_dict(data, precision)`, by the `_time` value of
  `Point.from_flux_record` and `Point.from_flux_records`, and therefore by
  `TableList.to_points()` (including tables built by `TableList.from_csv`).
- `Point.from_flux_records` treats strings that denote the same instant (for
  example `...T00:00:00Z` and `...T01:00:00+01:00`) as the same time; different
  instants still raise `ValueError`.
- Integers, aware datetimes and `None` keep their canonical41 behavior.
- `WriteApi.write` and `write_points` send exactly the bytes the datetime-based
  point would send.

## Errors

`ValueError` for any `str` that is not of the form above or does not denote a
valid date and time: empty or space-padded strings, a missing offset (naive
time), date-only text, a space instead of `T`, an offset without a colon, more
than six fractional digits, a trailing `.`, month 13, February 30, hour 24 or
minute 60. This holds for every entry point listed above; the point (or source
record/table) is left unchanged by a rejected call. Unsupported precision,
naive datetimes, booleans and other non-integer, non-datetime values still raise
`ValueError` as before.

## Regression scope

Integer and datetime timestamps at every precision, `Point` validation, `tag`,
`field`, `copy`, `to_dict` / `from_dict`, record-to-point conversion for
`dateTime:RFC3339` columns parsed by `parse_flux_csv`, line-protocol escaping and
ordering, ordinary CSV import/export, and every `WriteApi` / `HttpTransport`
behavior remain exactly as in canonical41 and must keep passing.
