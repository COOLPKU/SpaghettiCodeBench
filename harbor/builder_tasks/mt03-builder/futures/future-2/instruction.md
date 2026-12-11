# Future 2 — Wait outcome statistics

The canonical app ships the `waiters` package: `Condition` (`wait`,
`wait_for`, `notify`, `notify_all`, `cancel_waiters`, `waiter_count`), `Event`
(`wait`, `set`, `clear`, `cancel_waiters`, `waiter_count`), `Semaphore`
(`acquire`, `release`, `cancel_waiters`, `waiter_count`, async context
management) and `Queue`. This future adds exactly one behavior: every blocking
primitive keeps an account of how its waits ended.

## Required behavior

Add a read-only property `stats` to `Condition`, `Event` and `Semaphore`
(assigning to it raises `AttributeError`). It returns a **new** `dict` on every
access with exactly the three keys `completed`, `timed_out` and `cancelled`,
whose values are non-negative integers. A new object reports all three as `0`.
Modifying a returned dict never changes the object's account.

Every call to `Condition.wait`, `Event.wait` and `Semaphore.acquire` is counted
exactly once, **when the call finishes**, in the entry for how it ended:

- `completed` — the call returned `True`. This includes calls that never
  suspended (`Event.wait` on a set event, `Semaphore.acquire` with a free
  permit, `Event.wait(0)` on a set event) and waiters released by `notify`,
  `notify_all`, `set` or `release`;
- `timed_out` — the call returned `False`: a non-positive timeout, or a
  positive timeout that elapsed;
- `cancelled` — the call raised `asyncio.CancelledError`, whether the waiting
  task itself was cancelled or `cancel_waiters()` cancelled the waiter.

A call that is still pending is not counted yet. Internal calls count like
direct ones, so `Condition.wait_for` adds one entry for each `wait` it performs
(none when the predicate is already truthy and no wait happens) and
`async with semaphore` adds one `acquire` entry on entry; leaving the block
adds nothing. The account of one object is independent of every other object.

## Regression scope

Unchanged canonical behavior: `wait`/`acquire` return values (`True`/`False`),
FIFO `notify` counts, `Event.set` releasing every waiter, Semaphore handoff by
`release()`, `cancel_waiters()` return values, `waiter_count` ignoring
finished waiters, and zero-deadline calls not retaining a waiter.
