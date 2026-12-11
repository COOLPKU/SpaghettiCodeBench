# Task-scoped hooks

The `batchlite` package in this repository is complete: it offers a local asyncio broker with registered task functions, bounded enqueue, explicit `run_one`/`drain` execution, `TASK_CONTEXT`, before/after hooks, cancellation, capacity and shutdown. Keep every one of those behaviors; this change adds exactly one capability.

## Required behavior

Hooks can be attached to one registered name instead of the whole broker. Such a task hook behaves exactly like a broker-wide hook (same phases, same callback argument, sync or async, same error rules), but only runs for calls whose `task_name` equals that name:

- `add_task_hook(name, phase, callback)` appends the callback to the hooks of that name for `phase` (`"before"` or `"after"`). `remove_task_hook(name, phase, callback)` removes the first matching callback of that name and phase.
- Order for one call: in each phase the broker-wide hooks run first, in their registration order, and then the hooks of the call's name, in their registration order. This holds whichever kind of hook was registered first.
- Task hooks apply to every explicit execution path (`run_one`, `drain`, `run_until`, `close_and_drain`). Before task hooks see status `running` and `TASK_CONTEXT`; after task hooks see the final status. An error raised by a before task hook is stored as the call's failure (visible in `failures()` and `exception(handle)`), and an error raised by an after task hook propagates from the execution path, exactly as for broker-wide hooks.
- Task hooks belong to the exact registered name. An alias created with `register_alias` has none of its target's task hooks, and hooks added to an alias do not run for its target.
- `remove_hook` and `clear_hooks` keep their broker-wide meaning: they never see or remove task hooks (so `remove_hook` of a callback that is only a task hook raises `ValueError`, and `clear_hooks(phase)` leaves task hooks in place).
- `unregister(name)` discards the task hooks of that name: a name registered again later starts without any.

## Required public surface

- `Broker.add_task_hook(name, phase, callback) -> None`
- `Broker.remove_task_hook(name, phase, callback) -> None`
- Existing `add_hook`, `remove_hook`, `clear_hooks`, `unregister` and `register_alias` keep their names and results.

## Errors

- `add_task_hook` / `remove_task_hook` with an unregistered name: `KeyError`.
- `add_task_hook` with an unknown phase: `ValueError`; with a non-callable callback: `TypeError` (as `add_hook`).
- `remove_task_hook` with an unknown phase: `KeyError`; with a callback that is not among the task hooks of that name and phase: `ValueError` (as `remove_hook`).
- A failed call to either method changes nothing.

## Regression scope

All canonical41 behavior is preserved when no task hook exists: broker-wide hook ordering and error handling, `TASK_CONTEXT` set and reset, FIFO execution, stored failures, counters, capacity, cancellation/clear, scopes and shutdown.
