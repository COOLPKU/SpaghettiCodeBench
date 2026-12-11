# Future 2 — atomic fluent point update

The canonical app ships the `fluxslice` package with an editable `Point` that
validates names, serializes escaped line protocol, honors timestamp precision,
types field overrides, copies and round-trips through dictionaries. This change
adds exactly one capability: applying a field/tag batch in one atomic step.

## Required behavior

Add `Point.update(fields=None, tags=None) -> Point`.

- `fields` and `tags` are mappings (`None` means "no change for that side").
- Both mappings are snapshotted and **every** supplied key is validated as a
  non-empty string before either mapping on the point is touched, so a rejected
  call leaves the point byte-identical.
- After validation, tag entries are inserted or replaced first, then field
  entries, using the same value semantics as `Point.tag` / `Point.field`
  (values are stored verbatim, including `0`, `0.0`, `False`, `''` and `None`).
- The method returns the same `Point` so it can be chained, and an empty or
  absent argument is a no-op that still returns the point.
- Measurement, timestamp, precision and `field_types` are untouched, and the
  resulting line protocol reflects the new tag/field maps.

## Errors

- `ValueError` when a supplied tag key or field key is not a non-empty string;
  nothing is mutated in that case.
- `TypeError` when `fields` or `tags` is not a mapping; nothing is mutated in
  that case.

## Regression scope

`Point` construction, validation, `tag`, `field`, `time`, `copy`, `to_dict` /
`from_dict`, `from_flux_record` / `from_flux_records`, line-protocol escaping and
ordering, and every `WriteApi` / `HttpTransport` path (including flush, close and
loopback batching) remain exactly as in canonical41 and must keep passing.
