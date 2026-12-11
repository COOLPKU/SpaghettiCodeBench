# Pause and resume a task name

The `batchlite` package in this repository is complete: it offers a local asyncio broker with registered task functions, bounded enqueue, explicit `run_one`/`drain` execution, `TASK_CONTEXT`, before/after hooks, cancellation, capacity and shutdown. Keep every one of those behaviors; this change adds exactly one capability.

## Required behavior

A registered name can be paused. Calls of a paused name stay queued and are skipped by every explicit way of executing work, until the name is resumed:

- `pause(name)` pauses an existing registration, `resume(name)` lifts the pause and `is_paused(name)` reports it. Pausing or resuming twice is harmless. Names start un-paused. These three work on open and on closed brokers.
- Pausing is about execution only: `enqueue` of a paused name is still accepted and the paused calls still count as queued everywhere (`pending_count`, `queued`, `queued_for`, queue capacity, per-task capacity, `available_capacity`). `cancel` and `clear` still cancel them.
- `run_one()` executes the oldest queued call whose name is not paused and returns its handle. If every queued call is paused (or nothing is queued) it returns `None` and changes nothing, in particular `run_count()` stays the same. Paused calls keep their position in the queue: after `resume`, they run again in their original FIFO order relative to the other queued calls.
- `drain()` executes the runnable calls, in execution order, until none is left, and returns their handles. Paused calls remain queued. `close_and_drain()` closes the broker and then drains in the same way: runnable calls are executed and returned, paused calls remain queued (they can be run later with `resume` and `drain`, as for any closed broker).
- `run_until(handle)` executes runnable calls in FIFO order until `handle` is no longer queued and returns it; paused calls before the target are skipped and stay queued, calls after the target stay queued. If the target is still queued while its name is paused, `RuntimeError` is raised, and nothing is executed when the name is already paused on entry. A handle that is no longer queued still performs no work, whatever the state of its name.
- Each registered name has its own pause state: an alias created with `register_alias` starts un-paused even when its target is paused, and pausing an alias does not pause its target.
- `unregister(name)` forgets the pause state: a name registered again later starts un-paused.

## Required public surface

- `Broker.pause(name) -> None`
- `Broker.resume(name) -> None`
- `Broker.is_paused(name) -> bool`
- Existing `run_one`, `drain`, `run_until`, `close_and_drain`, `cancel`, `clear`, `unregister` and the queue queries keep their names and results.

## Errors

- `pause`, `resume` and `is_paused` with an unregistered name: `KeyError`.
- `run_until` with a still queued target whose name is paused: `RuntimeError` (as above).
- Everything else keeps its canonical errors; in particular `unregister` of a name that still has queued calls (paused or not) raises `RuntimeError` and keeps the calls.

## Regression scope

All canonical41 behavior is preserved when nothing is paused: FIFO execution, hooks and `TASK_CONTEXT`, stored task failures, counters, capacity and per-task bounds, cancellation/clear, `async with` and `with` scopes (leaving `async with` still cancels every queued call, paused or not) and shutdown.
