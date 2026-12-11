# Future 3 — Semaphore.acquire_many

The canonical app ships the `waiters` package: `Semaphore` with `value`,
`locked`, `waiter_count`, `acquire`, `release`, `cancel_waiters` and async
context management, plus `Condition`, `Event` and `Queue`. This future adds
exactly one behavior: atomic reservation of several permits at once.

## Required behavior

Add `async Semaphore.acquire_many(count, timeout=None)`.

- `count` must be a positive non-bool integer.
- When at least `count` permits are free, the call consumes all `count` permits
  before returning. Otherwise it waits on the **same FIFO queue** as single
  `acquire()` calls and consumes permits only once the whole batch is available:
  the batch is all-or-nothing and never holds permits while still waiting.
- The call returns a handle. The handle exposes:
  - `count`: the number of permits in the batch;
  - `release()`: releases the whole batch, returns `True` the first time and
    `False` on later calls (idempotent);
  - `async with` support whose entry yields the handle and whose exit releases
    the batch exactly once.
- Releasing a batch restores free permits or hands them to blocked FIFO waiters
  exactly as repeated canonical `release()` calls would.

## Timeouts, cancellation and errors

- A batch that cannot be completed before `timeout` resolves to `False` with
  **no** permit retained: any permits already granted are returned, `value` is
  restored, and no waiter remains counted. This holds for a non-positive timeout
  (`Semaphore(2).acquire_many(3, timeout=0) is False` with `value == 2`), for a
  positive timeout that elapses, and is the same all-or-nothing rule for a
  cancelled acquisition, where `asyncio.CancelledError` propagates.
- `count` that is zero, negative, a `bool`, a float, a string or `None` raises
  `ValueError` before touching semaphore state.

## Regression scope

Unchanged canonical behavior: `value` and `locked()`, immediate `acquire()`,
zero-deadline `acquire`, single-permit FIFO handoff from `release()`, releasing
with no waiter incrementing `value`, `cancel_waiters()` on blocked single
acquirers, and `async with semaphore` acquiring and releasing one permit.
