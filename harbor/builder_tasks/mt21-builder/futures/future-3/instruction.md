# Atomic batch enqueue

The `batchlite` package in this repository is complete: it offers a local asyncio broker with registered task functions, bounded enqueue, explicit `run_one`/`drain` execution, `TASK_CONTEXT`, before/after hooks, cancellation, capacity and shutdown. Keep every one of those behaviors; this change adds exactly one capability.

## Required behavior

A new `enqueue_many(calls)` submits several calls at once with all-or-nothing semantics:

- `calls` is an iterable of `(name, args, kwargs)` triples, consumed once. `args` is a tuple or list of positional arguments and `kwargs` a dict of keyword arguments, so a triple stands for `enqueue(name, *args, **kwargs)`.
- On success it returns a tuple with one queued `Handle` per triple, in the order of `calls`. The handles are exactly those that the same sequence of `enqueue` calls would have produced: appended after the already queued calls in FIFO order, with increasing ids, the same `task_name`, `args` tuple and copied `kwargs`, and `call_count`, `task_ids`, `pending_count`, `queued`, `queued_for` and `available_capacity` updated accordingly. Later changes to the caller's `args`/`kwargs` containers do not reach the handles.
- An empty `calls` returns `()` and changes nothing.
- The whole batch is validated before anything is accepted, as if its calls were enqueued one after the other: each call must be acceptable for the broker state that the earlier calls of the same batch would have produced. This includes registration and disabled state of every name (aliases count as names of their own), the broker-wide queue capacity and the per-task capacity, where the earlier calls of the batch occupy slots.
- If any call would be refused, `enqueue_many` raises exactly the error that the first refused call would have raised from `enqueue` (a batch whose first problem is an unknown name raises `KeyError` even if a later call would overflow), and the broker is left exactly as it was: no handle, no id, no counter, no queue change, and `available_capacity` unchanged. Calls enqueued afterwards behave as if the failed batch had never been attempted.
- A closed broker raises `RuntimeError` for any `enqueue_many`, including an empty one.

## Required public surface

- `Broker.enqueue_many(calls) -> tuple[Handle, ...]`
- Existing `enqueue`, `disable`/`enable`, `set_task_capacity`, `configure_capacity`, `register_alias`, `shutdown` and the queue queries keep their names and results.

## Errors

- Unknown name in a call: `KeyError`.
- Disabled name in a call, or closed broker: `RuntimeError`.
- Batch exceeding the free broker capacity or the per-task capacity of a name: `OverflowError`.
- Errors are the ones `enqueue` raises for the same condition; none of them leaves a partial batch behind.

## Regression scope

All canonical41 behavior is preserved: `enqueue` keeps its results and errors, FIFO execution of batch-enqueued calls through `run_one`/`drain`/`run_until`/`close_and_drain`, hooks, `TASK_CONTEXT`, failures, counters, cancellation/clear, scopes and shutdown.
