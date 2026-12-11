# Cancel a running call

The `batchlite` package in this repository is complete: it offers a local asyncio broker with registered task functions, bounded enqueue, explicit `run_one`/`drain` execution, `TASK_CONTEXT`, before/after hooks, cancellation, capacity and shutdown. Keep every one of those behaviors; this change adds exactly one capability.

## Required behavior

`cancel` only handles queued calls. A new `cancel_running(handle)` stops a call that is currently executing inside one of the explicit execution paths (`run_one`, `drain`, `run_until` or `close_and_drain`), while the broker keeps working:

- `cancel_running(handle)` is synchronous. If `handle` is currently `running` and its before hooks or its task body are suspended at an `await`, it interrupts them (the awaiting code receives `asyncio.CancelledError`, so `finally` blocks of the task run, and the rest of the before hooks and the body are not executed) and returns `True`.
- The execution path that was running the call does not raise. It finishes the call as a *cancelled* call: `handle.status` and `task_status(handle)` become `cancelled` (no error and no value are recorded, so `exception(handle)` is `None`), the after hooks still run with that final status, `TASK_CONTEXT` is reset as for any other call, and the path returns as usual: `run_one` returns the same handle, `drain` and `close_and_drain` carry on with the next queued call and include the cancelled handle in the returned list in execution order, and `run_until` goes on until its target is no longer queued.
- A cancelled running call is still a call that was removed from the queue for execution: `run_count()` counts it. It is neither a succeeded nor a failed call: `completed()` and `failures()` do not list it, and `cancel(handle)` still returns `False` for it. It stays listed by `task_ids()` and counted by `call_count()`.
- `cancel_running(handle)` returns `False`, and changes nothing, for a handle that is `queued`, `succeeded`, `failed` or `cancelled`, for a handle whose call is already past its body (for example while the after hooks run), and when called a second time for a call that is already being cancelled.
- Cancelling one running call never touches the other calls: queued calls stay queued, and calls that other `run_one` invocations are running at the same moment continue.
- Ordinary task exceptions, hook errors and the canonical propagation of after hook errors are unchanged.

## Required public surface

- `Broker.cancel_running(handle) -> bool`
- Existing `run_one`, `drain`, `run_until`, `close_and_drain`, `cancel`, `clear`, `completed`, `failures`, `exception`, `run_count` and the status queries keep their names and results.

## Errors

- `cancel_running` never raises for a handle of this broker; the outcome is reported by the returned boolean. Handles of another broker are outside the supported domain.
- Everything else keeps its canonical errors.

## Regression scope

All canonical41 behavior is preserved: FIFO execution, results and stored failures, hooks and their ordering, `TASK_CONTEXT` set and reset (including on errors), queue bookkeeping, capacity, cancellation/clear of queued calls, scopes and shutdown, and the single-call `run_one` path used by `drain`, `run_until` and `close_and_drain`.
