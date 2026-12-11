# Future 5 — task priority as the tie-break of run ordering

The canonical app ships the `skedlite` package: `ScheduledTask`,
`ScheduleRegistry`, `is_due`, `next_run`, `upcoming`, `merge_schedules`,
`schedule_report`, `report_lines`, `due_between` and the cron field parsers, all
with deterministic, explicit-datetime behavior. Registry-level answers are
ordered by instant and then by task name. This change adds exactly one
capability: an explicit priority that decides ties before the name does.

## Required behavior

Add a keyword argument `priority` to `ScheduledTask`, stored as the attribute
`priority` (default `0`):

```python
ScheduledTask(task_name="sync", run_at=..., interval_seconds=600, priority=5)
```

Any `int` is a valid priority, including negative numbers and zero. A higher
number ranks first. The new ordering rules are:

- `registry.due(at)`: ordered by anchor time (`run_at`), then priority
  (highest first), then task name.
- `registry.upcoming(after, count)`: `(instant, name)` pairs ordered by instant,
  then priority (highest first), then name. The list is truncated to `count`
  after that ordering, so among tasks that run at the same instant the
  higher-priority ones are the ones that survive truncation.
- `due_between(registry, start, end)`: `(instant, name)` pairs ordered by
  instant, then priority (highest first), then name.

The returned pairs keep their published `(datetime, name)` shape. Priority never
outranks the instant: an earlier instant (or earlier anchor, for `due`) always
comes first.

Priority is only a tie-break for those three registry queries. The following
keep their published ordering and results: `registry.tasks` and `registry.names`
(registration order), `report_lines` (task-name order), `schedule_report` (all
keys and values), `registry.find`, `registry.select`, `remove_if` and the
per-task functions.

`with_labels` and `with_payload` copies carry the priority forward, and
`merge_schedules` keeps the task records, so merged registries rank by the same
priorities.

## Errors

`priority` must be a non-`bool` `int`: any other value (`float`, `str`, `None`,
`bool`, ...) raises `TypeError` during `ScheduledTask` construction, so a failed
`registry.add(ScheduledTask(...))` leaves the registry unchanged. No `ValueError`
is added: every `int`, negative or large, is accepted.

## Regression scope

When every task has the default priority `0` the three queries return exactly
their canonical41 results (same tuples, same order). Run-instant calculation
(`next_run`, `is_due`, `upcoming`) is unchanged, and existing validation,
`add`, duplicate-name rejection and the other registry operations are
unchanged.
