# Future 2 — pausing registered tasks

The canonical app ships the `skedlite` package: `ScheduledTask`,
`ScheduleRegistry`, `is_due`, `next_run`, `upcoming`, `merge_schedules`,
`schedule_report`, `report_lines`, `due_between` and the cron field parsers, all
with deterministic, explicit-datetime behavior. This change adds exactly one
capability: a pause state that lives on the registry and that every
registry-level run query must respect.

## Required behavior

Add three members to `ScheduleRegistry`:

- `pause(name)` marks the task registered as `name` as paused and returns that
  task. Pausing an already paused task is a no-op.
- `resume(name)` clears the mark and returns the task. Resuming a task that is
  not paused is a no-op.
- `paused` is a property returning a fresh list of the paused task names in
  registration order. A new registry has none.

A paused task is skipped by every registry-level run query:

- `registry.due(at)` omits it and `registry.upcoming(after, count)` omits its
  instants before the list is truncated to `count`;
- `due_between(registry, start, end)` omits its run instants;
- `schedule_report(registry, after)` still counts the task (`count`, the kind
  counts, `repeating`, `labels`) but its `next[name]` is `None` and it is never
  counted in `overdue`;
- `report_lines(registry, after)` renders it as
  `<name> kind=<kind> next=paused`, still in task-name order.

Pausing never changes the task or the task-level functions: `is_due`,
`next_run` and `upcoming(task, ...)` called on the paused task itself, and
`registry.get`, `find`, `select`, `tasks`, `names`, `len` and `in`, behave as
before.

Pause state follows the registered task:

- `remove(name)` and `remove_if(predicate)` drop the pause state of the removed
  tasks, so a task added again under that name starts active;
- `merge_schedules(*registries)` keeps first-registration-wins; the kept task
  carries the paused state it had in the registry it was taken from, and the
  input registries (and their pause state) are never modified.

## Errors

`pause(name)` and `resume(name)` raise `KeyError` whose message contains `name`
when no task is registered under it; the registry (including its paused list)
is unchanged.

## Regression scope

A registry with no paused task keeps its canonical41 `due`, `upcoming`,
`due_between`, `schedule_report` (same keys, `overdue` rule unchanged) and
`report_lines` results and ordering. `add`, duplicate-name rejection and
the other published registry operations are unchanged.
