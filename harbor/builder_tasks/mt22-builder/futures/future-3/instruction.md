# Future 3 — cron offset seconds

The canonical app ships the `skedlite` package whose three-field cron schedules
(`minute hour weekday`) match on the unshifted minute grid: `next_run` returns
whole-minute instants and `is_due` only accepts instants whose second and
microsecond are zero. This change adds exactly one capability: a whole-second
offset applied to the computed instants of cron records.

## Required behavior

Add a `cron_offset_seconds` attribute to `ScheduledTask`:

```python
ScheduledTask(..., cron="* * *", cron_offset_seconds=30)
```

- `cron_offset_seconds` defaults to `0`, which reproduces the canonical41
  minute-grid behavior exactly.
- For a cron record the offset shifts every returned run instant by that many
  seconds. Field matching keeps using the unshifted minute grid, so a record
  with `cron="0 * *"` and an offset of `30` runs at `HH:00:30`, not at a
  redefined `HH:00` field.
- `next_run`, `upcoming` and `due_between` return the shifted instants;
  `is_due` reports `True` only at those shifted instants and `False` on the
  bare grid minute.
- Offsets are whole seconds and may exceed 60; a 90-second offset therefore
  produces instants one minute and thirty seconds past the matched grid minute.
- `with_labels` and `with_payload` copies carry the offset forward.
- Records without an offset keep byte-identical `next_run` and report output.

## Errors

`cron_offset_seconds` must be a non-`bool` integer. A non-integer value raises
`TypeError`; a negative value raises `ValueError`. Both are raised during
`ScheduledTask` construction.

## Regression scope

Interval and one-shot triggers, and cron records with the default zero offset,
retain canonical41 `next_run`, `is_due`, `upcoming` and `schedule_report`
results. Field parsing (`parse_cron_field`, `parse_weekday_field`,
`cron_fields`) is unchanged.
