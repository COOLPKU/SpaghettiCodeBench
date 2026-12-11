# Future 1 — inclusive `until` end bound for repeating schedules

The canonical app ships the `skedlite` package: `ScheduledTask`,
`ScheduleRegistry`, `is_due`, `next_run`, `upcoming`, `merge_schedules`,
`schedule_report`, `report_lines`, `due_between` and the cron field parsers, all
with deterministic, explicit-datetime behavior. Interval and cron records repeat
forever. This change adds exactly one capability: an optional end bound that
every run calculation must respect.

## Required behavior

Add a keyword argument `until` to `ScheduledTask`, stored as the attribute
`until` (default `None`):

```python
ScheduledTask(task_name="sync", run_at=..., interval_seconds=600, until=...)
ScheduledTask(task_name="sync", run_at=..., cron="*/15 9 *", until=...)
```

- `until=None` reproduces the canonical41 behavior exactly: the record repeats
  forever.
- With an `until` datetime the record never runs at an instant later than
  `until`; an instant exactly equal to `until` is still a run (the bound is
  inclusive). `until` need not lie on the interval grid or on a whole minute.
- `next_run(task, after)` returns `None` when the first candidate instant after
  `after` would be later than `until`, and `upcoming(task, after, count)` stops
  early at the bound.
- `is_due(task, at)` is `False` for any `at` later than `until`, even when `at`
  lies on the interval grid or matches the cron fields. It stays `False`
  before the anchor.
- Everything that is derived from run instants honours the bound:
  `registry.due(at)`, `registry.upcoming(after, count)`, `due_between`,
  the `next` mapping and the `overdue` count of `schedule_report` (a bounded
  record whose last run is behind `after` has `next` of `None` and, because
  its anchor is not after `after`, counts as overdue), and `report_lines`
  (`next=none` once exhausted).
- `with_labels` and `with_payload` copies carry `until` forward.
- `merge_schedules` keeps the task records themselves, so bounded records stay
  bounded in the merged registry.

## Errors

All of these are raised during `ScheduledTask` construction (so a failed
`registry.add(ScheduledTask(...))` leaves the registry unchanged):

- an `until` that is neither `None` nor a `datetime` raises `TypeError` (this
  check comes first);
- an `until` on a record that has neither `interval_seconds` nor `cron`
  (a one-shot record) raises `ValueError`;
- an `until` earlier than `run_at` raises `ValueError`; an `until` equal to
  `run_at` is valid and allows exactly one run.

## Regression scope

Records without `until` keep their canonical41 `next_run`, `is_due`,
`upcoming`, `due_between`, `registry.due`, `registry.upcoming`,
`schedule_report` and `report_lines` results and ordering. `schedule_report`
keeps exactly its published keys.
