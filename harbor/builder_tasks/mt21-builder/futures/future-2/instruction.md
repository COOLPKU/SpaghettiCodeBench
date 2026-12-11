# Per-task failure limit

The `batchlite` package in this repository is complete: it offers a local asyncio broker with registered task functions, bounded enqueue, explicit `run_one`/`drain` execution, `TASK_CONTEXT`, before/after hooks, cancellation, capacity and shutdown. Keep every one of those behaviors; this change adds exactly one capability.

## Required behavior

The broker counts failed calls per exact task name and can refuse new calls of a name that has failed too often:

- A call counts as a failure of its `task_name` at the moment it becomes `failed`, whatever the cause: an exception raised by the task body, or an exception raised by a before hook (which is stored as a task failure). It is counted exactly once, and also when an after hook then raises out of the run. Succeeded calls, cancelled calls (`cancel`, `clear`, leaving `async with`) and calls that never ran are not counted. Counting happens in every explicit execution path (`run_one`, `drain`, `run_until`, `close_and_drain`).
- `failure_count(name)` returns that count, which is `0` for a registered name that never failed. Failures are counted for every name, with or without a limit.
- `set_failure_limit(name, limit)` sets an `int >= 1` limit (booleans excluded) for an existing registration; `set_failure_limit(name, None)` removes it. Setting a limit changes no existing call and no count.
- While `failure_count(name) >= limit`, `enqueue(name, ...)` is refused with `RuntimeError`. A refused enqueue changes nothing: no handle, no id, no call count, no queue change. The check is made at enqueue time, so lowering a limit to or below the current count refuses immediately and raising or removing it accepts again. Calls of that name that were already queued stay queued and still run, whether or not the limit is reached meanwhile; other names are never affected.
- `reset_failures(name)` sets the count back to `0`, returns the count it cleared, and so lets the name be enqueued again.
- Each registered name keeps its own count and limit. An alias created with `register_alias` starts with no limit and count `0`, and its failures are never added to its target (nor the reverse).
- `unregister(name)` forgets both the limit and the count: a name registered again later starts with none.

## Required public surface

- `Broker.set_failure_limit(name, limit) -> None`
- `Broker.failure_count(name) -> int`
- `Broker.reset_failures(name) -> int`
- Existing `enqueue`, `run_one`, `drain`, `run_until`, `close_and_drain`, `failures`, `exception`, `unregister` and `register_alias` keep their names and results.

## Errors

- `set_failure_limit`, `failure_count` and `reset_failures` with an unregistered name: `KeyError`.
- `set_failure_limit` with a limit that is neither `None` nor an `int >= 1` (`0`, negatives, booleans, floats, strings): `ValueError`, and the previous limit is kept.
- `enqueue` of a name at its limit: `RuntimeError` (as above).
- Everything else keeps its canonical errors, for example `OverflowError` for a full queue and `RuntimeError` for a closed broker or a disabled name.

## Regression scope

All canonical41 behavior is preserved when no limit is set: FIFO execution, failed calls stored on their handles (`failures()` order, `exception(handle)`), hook ordering and error propagation, `TASK_CONTEXT` reset, counters, capacity and per-task bounds, cancellation/clear, disable/enable, scopes and shutdown.
