# Future 4 — dict and list serialization of tasks and registries

The canonical app ships the `skedlite` package: `ScheduledTask`,
`ScheduleRegistry`, `is_due`, `next_run`, `upcoming`, `merge_schedules`,
`schedule_report`, `report_lines`, `due_between` and the cron field parsers, all
with deterministic, explicit-datetime behavior. This change adds exactly one
capability: a plain-data representation of tasks and registries that rebuilds
records through the existing construction rules.

## Required behavior

`ScheduledTask.to_dict()` returns a new dict with exactly these keys:

| key | value |
|---|---|
| `task_name` | the task name |
| `run_at` | `run_at.isoformat()` |
| `interval_seconds` | the int, or `None` |
| `cron` | the string, or `None` |
| `labels` | a copy of the labels dict |
| `args` | the positional payload as a **list** |
| `kwargs` | a copy of the kwargs dict |

Every call returns fresh containers; mutating the result never changes the
task, and the result is JSON-compatible whenever the payload is.

`ScheduledTask.from_dict(data)` is a classmethod that returns a new
`ScheduledTask` from such a dict:

- `task_name` and `run_at` are required; `interval_seconds`, `cron`, `labels`,
  `args` and `kwargs` are optional and default exactly like the constructor
  (explicit `None` values, as produced by `to_dict`, are accepted). Optional
  `labels`, `args` and `kwargs` containers are copied, so later mutation of
  `data` never changes the task.
- `run_at` must be an ISO 8601 string in the form `datetime.isoformat()`
  produces (parse it with `datetime.fromisoformat`).
- The record is built through the normal construction and validation rules, so
  every published `ScheduledTask` error (blank name, interval/cron rules,
  non-dict labels or kwargs, string `args`, ...) surfaces unchanged, with the
  same exception type.
- `ScheduledTask.from_dict(t.to_dict())` has the same fields, kind and
  behavior as `t`, also after a `json.dumps` / `json.loads` round trip.

`ScheduleRegistry.to_list()` returns `[task.to_dict() for task in tasks]` in
registration order (a fresh list of fresh dicts). `ScheduleRegistry.from_list(items)`
is a classmethod that returns a **new** registry built by registering
`ScheduledTask.from_dict(item)` for every item in order, using the normal
`add` rules (so a duplicate name raises). A rebuilt registry behaves identically
to the original for `next_run`, `is_due`, `upcoming`, `registry.due`,
`registry.upcoming`, `due_between`, `schedule_report`, `report_lines`,
`with_labels`, `with_payload` and `merge_schedules`.

## Errors

- `from_dict` raises `TypeError` when `data` is not a `dict` or when `run_at`
  is not a string; it raises `ValueError` when `task_name` or `run_at` is
  missing, when a key outside the seven above is present, or when the `run_at`
  string is not a valid ISO 8601 datetime.
- `from_list` raises `TypeError` when `items` is neither a list nor a tuple and
  when an item is not a dict; every other error (including duplicate names) is
  the one `from_dict` / `add` raises. No registry is returned on error.

## Regression scope

Constructor validation, `with_labels`, `with_payload`, `add`, duplicate-name
rejection and every published run calculation are unchanged. Existing records
gain no new attribute that changes `next_run`, `is_due`, `schedule_report` or
`report_lines` output.
