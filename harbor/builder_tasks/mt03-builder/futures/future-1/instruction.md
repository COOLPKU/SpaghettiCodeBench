# Future 1 — Closing the primitives

The canonical app ships the `waiters` package: `Condition` (`waiter_count`,
`wait`, `notify`, `notify_all`, `cancel_waiters`, `wait_for`, async context
management), `Event` (`is_set`, `set`, `clear`, `wait`, `waiter_count`,
`cancel_waiters`), `Semaphore` (`value`, `locked`, `acquire`, `release`,
`waiter_count`, `cancel_waiters`, async context management) and `Queue`
(`put_nowait`, `get_nowait`, `peek`, `clear`, `drain`, `qsize`, `empty`,
`full`). This future adds exactly one behavior: an orderly shutdown (`close`)
that every one of the four primitives honors in the same way.

## Required behavior

Add an exception class `waiters.Closed` (a subclass of `Exception`, not of
`asyncio.CancelledError`) and give `Condition`, `Event`, `Semaphore` and `Queue`
each:

- a read-only property `closed`, `False` on a new object;
- a method `close() -> int`. The first call marks the object closed and
  returns the number of pending waiters it failed (always `0` for `Queue`,
  which has no waiters). Every later call is a no-op that returns `0`.

**Pending waiters.** A blocked `Condition.wait()` / `Condition.wait_for()`,
`Event.wait()` and `Semaphore.acquire()` (including the entry of
`async with semaphore`), with or without a timeout, fail by raising `Closed`
when `close()` runs. They do not return `False` and do not raise
`asyncio.CancelledError`. `waiter_count` is already `0` when `close()` returns.
A waiter that `notify`, `set` or `release` had already released before the
`close()` keeps its normal result (`True`); only the still-pending ones fail
and are counted in the return value.

**After close**, per primitive:

- `Condition.wait(timeout)` raises `Closed` for every timeout, including `0`,
  without registering a waiter. `wait_for(predicate, timeout)` evaluates the
  predicate first as before: a truthy result is returned, a falsy result
  raises `Closed` (for every timeout). `notify(n)` still validates `n` first
  (invalid counts raise `ValueError` as published) and otherwise returns `0`;
  `notify_all()` and `cancel_waiters()` return `0`; `async with condition`
  still yields the condition.
- `Event.wait(timeout)` raises `Closed` for every timeout and whether or not
  the flag is set. `set`, `clear`, `is_set`, `waiter_count` (`0`) and
  `cancel_waiters()` (`0`) keep working.
- `Semaphore.acquire(timeout)` raises `Closed` for every timeout and even when
  permits are free, without consuming one; `async with semaphore` raises
  `Closed` on entry. `release()` still adds a permit to `value`; `value`,
  `locked()`, `waiter_count` (`0`) and `cancel_waiters()` (`0`) keep working.
- `Queue.put_nowait(item)` raises `Closed` (also when the queue is full, in
  place of `asyncio.QueueFull`) and stores nothing. `get_nowait()` and `peek()`
  keep returning the stored items in FIFO order, and raise `Closed` instead of
  `asyncio.QueueEmpty` once nothing is left. `clear()`, `drain()`, `qsize()`,
  `empty()` and `full()` are unchanged.

Closing one object never affects any other object.

## Regression scope

Unchanged canonical behavior on objects that were not closed: FIFO
`notify`/`notify_all`/`cancel_waiters` accounting, zero-deadline waits and
acquires returning `False`, Event release on `set`, Semaphore FIFO handoff,
`QueueEmpty` / `QueueFull` errors and `ValueError` validation of `notify(n)`.
