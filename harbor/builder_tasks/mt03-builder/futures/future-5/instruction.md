# Future 5 — Blocking Queue operations

The canonical app ships the `waiters` package. `Queue(maxsize=0)` offers
`put_nowait`, `get_nowait`, `peek`, `clear`, `drain`, `qsize`, `empty` and
`full`, and has no way to wait: it raises `asyncio.QueueFull` /
`asyncio.QueueEmpty` instead. `Condition`, `Event` and `Semaphore` already
offer blocking calls with `waiter_count`, `cancel_waiters()` and
zero-deadline timeouts. This future adds exactly one behavior: awaitable
`put`/`get` on `Queue` that stay consistent with every existing non-blocking
operation.

## Required behavior

Add to `Queue`:

- `async get(timeout=None)`, `async put(item, timeout=None)`;
- a read-only `waiter_count` property (assignment raises `AttributeError`), the number of pending (not yet
  finished) blocked `get` and `put` calls together;
- `cancel_waiters() -> int`, cancelling every pending blocked `get` and `put`
  and returning how many it cancelled (`0` when none).

**get.** When an item is stored it returns the oldest one at once, exactly like
`get_nowait()`. Otherwise it blocks, in FIFO order with other blocked `get`
calls, until an item is put. A `put` or `put_nowait` on a queue that has
pending getters does not store the item: it is handed directly to the oldest
still-pending getter (`qsize()` stays `0`).

**put.** When the queue is not full it behaves exactly like `put_nowait(item)`
(including handing the item to a pending getter) and returns `None`. When the
queue is full it blocks, in FIFO order with other blocked `put` calls, until a
slot is free. A slot is freed by `get`, `get_nowait`, `clear` and `drain`.
**Inside that very call**, before it returns, the oldest pending putters'
items are appended to the queue in FIFO order for as many free slots as exist
(so `qsize()` and `full()` already reflect them), and those `put` calls
complete. `clear()` returns the count and `drain()` the list of items that
were stored *before* those admissions. A queue with `maxsize=0` is unbounded
and `put` never blocks.

## Timeouts, cancellation and errors

- A `get` or `put` that cannot finish within `timeout` raises
  `asyncio.TimeoutError`. A non-positive `timeout` raises it immediately,
  without registering a waiter, whenever the call could not complete at once;
  a call that can complete at once still completes.
- A timed-out or cancelled `put` stores nothing. A timed-out or cancelled `get`
  consumes nothing: the next put goes to the next pending getter, or is stored.
  Cancellation (of the awaiting task or by `cancel_waiters()`) propagates
  `asyncio.CancelledError` and leaves no counted waiter.
- `put_nowait` on a full queue still raises `asyncio.QueueFull` and stores
  nothing, whether or not putters are pending; `get_nowait` and `peek` on an
  empty queue still raise `asyncio.QueueEmpty`, whether or not getters are
  pending.

## Regression scope

Unchanged canonical behavior: FIFO order, `qsize`/`empty`/`full`, `peek`
without removal, `clear()` and `drain()` return values and emptying,
`ValueError` for an invalid `maxsize`, and the existing `put_nowait` /
`get_nowait` errors.
