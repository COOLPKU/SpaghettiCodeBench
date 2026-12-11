# Future 4 — Waiter priorities

The canonical app ships the `waiters` package: `Condition` (`wait`, `wait_for`,
`notify`, `notify_all`, `cancel_waiters`, `waiter_count`), `Event` (`wait`,
`set`, `clear`, `cancel_waiters`, `waiter_count`), `Semaphore` (`acquire`,
`release`, `cancel_waiters`, `waiter_count`, async context management) and
`Queue`. Today blocked waiters are served in arrival order. This future adds
exactly one behavior: a priority that every blocking primitive honors when it
chooses whom to serve next.

## Required behavior

Add an optional `priority=0` parameter (pass it by keyword) to
`Condition.wait(timeout=None, priority=0)`,
`Condition.wait_for(predicate, timeout=None, priority=0)`,
`Event.wait(timeout=None, priority=0)` and
`Semaphore.acquire(timeout=None, priority=0)`.

- A priority is an integer (negative values are allowed). **A higher number is
  served earlier**; waiters with the same priority are served in arrival
  order. A waiter's rank is fixed when it registers.
- `Condition.notify(n)` wakes the `n` best-ranked pending waiters and returns
  the number woken. `Condition.notify_all()` wakes every pending waiter, and
  the woken waiters resume in rank order.
- `Event.set()` releases every pending waiter as before; they resume in rank
  order.
- `Semaphore.release()` hands the permit to the best-ranked pending acquirer;
  with nobody pending it increments `value` as before.
- `Condition.wait_for` registers each of its internal waits with the given
  priority (a fresh arrival time every time it waits again).
- `async with semaphore` acquires with the default priority `0`.
- Waiters that already finished (timed out, cancelled) are skipped when serving.
  `waiter_count`, timeouts, `cancel_waiters()` and all return values are
  unchanged and do not depend on priorities.

## Errors

`priority` that is not an integer, or is a `bool` (for example `1.5`, `'1'`,
`None`, `True`), raises `ValueError` **before anything else happens** in each
of the four calls: before `wait_for` evaluates its predicate, before an event
that is already set or a free semaphore permit would complete the call
immediately, and before a zero-deadline call would return `False`. Nothing is
registered and no state changes.

## Regression scope

Unchanged canonical behavior when `priority` is not passed: FIFO `notify`
counts, `notify_all`, Event release on `set`, Semaphore FIFO handoff,
`wait_for` re-checking its predicate, zero-deadline calls returning `False`
without retaining a waiter, and `cancel_waiters()` counts.
