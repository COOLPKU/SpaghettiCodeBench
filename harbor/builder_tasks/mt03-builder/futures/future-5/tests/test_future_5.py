"""Future 5: awaitable Queue.put/get consistent with the non-blocking operations."""

import asyncio

import waiters


async def turn(times=2):
    """Give already-scheduled tasks a deterministic loop turn, no sleeping."""
    loop = asyncio.get_running_loop()
    for _ in range(times):
        gate = loop.create_future()
        loop.call_soon(gate.set_result, None)
        await gate


def raises(call, exc_type, label):
    try:
        call()
    except exc_type:
        return
    except BaseException as exc:
        raise AssertionError('%s: expected %s, got %r' % (label, exc_type.__name__, exc))
    raise AssertionError('%s: expected %s, nothing raised' % (label, exc_type.__name__))


async def raises_async(awaitable, exc_type, label):
    try:
        await awaitable
    except exc_type:
        return
    except BaseException as exc:
        raise AssertionError('%s: expected %s, got %r' % (label, exc_type.__name__, exc))
    raise AssertionError('%s: expected %s, nothing raised' % (label, exc_type.__name__))


async def start_getters(queue, count):
    tasks = []
    for _ in range(count):
        tasks.append(asyncio.create_task(queue.get()))
        await turn()
    return tasks


async def start_putters(queue, items):
    tasks = []
    for item in items:
        tasks.append(asyncio.create_task(queue.put(item)))
        await turn()
    return tasks


async def producers_by_entry_point():
    """Both put paths must hand items to pending getters."""

    async def via_put(queue, item):
        assert await queue.put(item) is None

    async def via_put_nowait(queue, item):
        assert queue.put_nowait(item) is None

    return [('put', via_put), ('put_nowait', via_put_nowait)]


async def test_pending_getters_receive_items_in_fifo_order_from_every_put_path():
    for label, produce in await producers_by_entry_point():
        queue = waiters.Queue(2)
        getters = await start_getters(queue, 3)
        assert queue.waiter_count == 3, label
        assert queue.qsize() == 0

        for position, item in enumerate(('a', 'b', 'c')):
            await produce(queue, item)
            await turn()
            assert getters[position].done(), label
            assert getters[position].result() == item, label
            assert queue.qsize() == 0, label
            assert queue.waiter_count == 2 - position, label
        assert queue.empty() is True

        await produce(queue, 'd')
        assert queue.qsize() == 1 and queue.peek() == 'd', label
        assert await queue.get() == 'd', label


async def test_get_returns_stored_items_at_once_in_fifo_order():
    queue = waiters.Queue()
    queue.put_nowait(1)
    await queue.put(2)
    assert await queue.get() == 1
    assert await queue.get(timeout=0) == 2
    assert queue.empty() is True
    assert queue.waiter_count == 0


async def test_every_slot_freeing_call_admits_blocked_putters_before_returning():
    def get_nowait(queue):
        return queue.get_nowait()

    async def get_coroutine(queue):
        return await queue.get()

    for label, free in (('get_nowait', get_nowait), ('get', get_coroutine)):
        queue = waiters.Queue(2)
        queue.put_nowait('a')
        queue.put_nowait('b')
        putters = await start_putters(queue, ['c', 'd', 'e'])
        assert queue.waiter_count == 3, label
        assert queue.full() is True and queue.qsize() == 2

        result = free(queue)
        if asyncio.iscoroutine(result):
            result = await result
        assert result == 'a', label
        assert queue.qsize() == 2 and queue.full() is True, label
        assert queue.waiter_count == 2, label
        assert queue.peek() == 'b', label
        await turn()
        assert putters[0].done() and not putters[1].done(), label

        result = free(queue)
        if asyncio.iscoroutine(result):
            result = await result
        assert result == 'b', label
        assert queue.qsize() == 2 and queue.waiter_count == 1, label
        await turn()
        assert putters[1].done() and not putters[2].done(), label
        assert queue.drain() == ['c', 'd']
        assert queue.qsize() == 1 and queue.peek() == 'e'
        assert queue.waiter_count == 0
        await asyncio.gather(*putters)
        assert queue.drain() == ['e']


async def test_clear_and_drain_admit_blocked_putters_after_taking_their_snapshot():
    for label in ('clear', 'drain'):
        queue = waiters.Queue(2)
        queue.put_nowait('a')
        queue.put_nowait('b')
        putters = await start_putters(queue, ['x', 'y', 'z'])
        assert queue.waiter_count == 3

        removed = getattr(queue, label)()
        if label == 'clear':
            assert removed == 2
        else:
            assert removed == ['a', 'b']
        assert queue.qsize() == 2 and queue.full() is True, label
        assert queue.waiter_count == 1, label
        await turn()
        assert putters[0].done() and putters[1].done() and not putters[2].done(), label
        assert queue.peek() == 'x', label

        removed = getattr(queue, label)()
        assert removed == 2 if label == 'clear' else removed == ['x', 'y']
        assert queue.qsize() == 1 and queue.peek() == 'z', label
        assert queue.waiter_count == 0, label
        await asyncio.gather(*putters)
        assert queue.drain() == ['z']

    unbounded = waiters.Queue()
    for item in range(5):
        assert await unbounded.put(item) is None
    assert unbounded.waiter_count == 0
    assert unbounded.drain() == [0, 1, 2, 3, 4]


async def test_timeouts_raise_timeout_error_and_leave_no_trace():
    queue = waiters.Queue(1)
    await raises_async(queue.get(timeout=0), asyncio.TimeoutError, 'get(0) empty')
    await raises_async(queue.get(timeout=-1), asyncio.TimeoutError, 'get(-1) empty')
    await raises_async(queue.get(timeout=0.02), asyncio.TimeoutError, 'get(0.02) empty')
    assert queue.waiter_count == 0

    queue.put_nowait('a')
    await raises_async(queue.put('b', timeout=0), asyncio.TimeoutError, 'put(0) full')
    await raises_async(queue.put('b', timeout=0.02), asyncio.TimeoutError, 'put(0.02) full')
    assert queue.waiter_count == 0
    assert queue.qsize() == 1 and queue.peek() == 'a'
    assert queue.get_nowait() == 'a'
    assert queue.empty() is True, 'a timed-out put must not be admitted later'

    queue.put_nowait('c')
    assert await queue.get(timeout=0) == 'c'
    assert await queue.put('d', timeout=0) is None
    assert queue.peek() == 'd'

    timed_out = waiters.Queue()
    pending = asyncio.create_task(timed_out.get(timeout=0.02))
    await turn()
    assert timed_out.waiter_count == 1
    await raises_async(pending, asyncio.TimeoutError, 'pending get timeout')
    assert timed_out.waiter_count == 0
    timed_out.put_nowait('kept')
    assert timed_out.qsize() == 1


async def test_cancelled_waiters_consume_and_store_nothing():
    queue = waiters.Queue()
    first, second = await start_getters(queue, 2)
    first.cancel()
    results = await asyncio.gather(first, return_exceptions=True)
    assert isinstance(results[0], asyncio.CancelledError)
    assert queue.waiter_count == 1
    queue.put_nowait('x')
    assert await second == 'x'
    assert queue.qsize() == 0

    cancelled = asyncio.create_task(queue.get())
    await turn()
    cancelled.cancel()
    queue.put_nowait('y')
    await asyncio.gather(cancelled, return_exceptions=True)
    assert queue.qsize() == 1 and queue.peek() == 'y'
    assert queue.waiter_count == 0

    full = waiters.Queue(1)
    full.put_nowait('a')
    doomed, survivor = await start_putters(full, ['b', 'c'])
    doomed.cancel()
    results = await asyncio.gather(doomed, return_exceptions=True)
    assert isinstance(results[0], asyncio.CancelledError)
    assert full.waiter_count == 1
    assert full.get_nowait() == 'a'
    await turn()
    assert survivor.done()
    assert full.drain() == ['c']


async def test_cancel_waiters_cancels_getters_and_putters_and_counts_them():
    empty = waiters.Queue(1)
    getters = await start_getters(empty, 2)
    assert empty.cancel_waiters() == 2
    results = await asyncio.gather(*getters, return_exceptions=True)
    assert all(isinstance(r, asyncio.CancelledError) for r in results)
    assert empty.waiter_count == 0
    assert empty.cancel_waiters() == 0
    empty.put_nowait('after')
    assert empty.qsize() == 1

    full = waiters.Queue(1)
    full.put_nowait('kept')
    putters = await start_putters(full, ['x', 'y'])
    assert full.waiter_count == 2
    assert full.cancel_waiters() == 2
    results = await asyncio.gather(*putters, return_exceptions=True)
    assert all(isinstance(r, asyncio.CancelledError) for r in results)
    assert full.waiter_count == 0
    assert full.get_nowait() == 'kept'
    assert full.empty() is True
    assert full.cancel_waiters() == 0


async def test_non_blocking_operations_keep_their_errors_with_waiters_pending():
    full = waiters.Queue(1)
    full.put_nowait('a')
    putters = await start_putters(full, ['b'])
    raises(lambda: full.put_nowait('c'), asyncio.QueueFull, 'put_nowait full with putters')
    assert full.qsize() == 1 and full.waiter_count == 1
    assert full.peek() == 'a'
    assert full.get_nowait() == 'a'
    assert full.peek() == 'b'
    await asyncio.gather(*putters)

    empty = waiters.Queue()
    getters = await start_getters(empty, 1)
    raises(empty.get_nowait, asyncio.QueueEmpty, 'get_nowait with getters')
    raises(empty.peek, asyncio.QueueEmpty, 'peek with getters')
    assert empty.clear() == 0
    assert empty.drain() == []
    assert empty.waiter_count == 1
    empty.put_nowait('z')
    assert await getters[0] == 'z'

    try:
        empty.waiter_count = 3
    except AttributeError:
        pass
    else:
        raise AssertionError('waiter_count must be read-only')
    for bad in (-1, True):
        raises(lambda: waiters.Queue(bad), ValueError, 'Queue(%r)' % (bad,))


async def test_published_queue_behavior_is_unchanged():
    queue = waiters.Queue(2)
    assert queue.empty() is True and queue.full() is False and queue.qsize() == 0
    queue.put_nowait('a')
    queue.put_nowait('b')
    assert queue.full() is True and queue.qsize() == 2
    raises(lambda: queue.put_nowait('c'), asyncio.QueueFull, 'full')
    assert queue.peek() == 'a' and queue.qsize() == 2
    assert queue.get_nowait() == 'a'
    assert queue.clear() == 1
    assert queue.clear() == 0
    raises(queue.get_nowait, asyncio.QueueEmpty, 'empty')
    assert queue.waiter_count == 0


async def main():
    await test_pending_getters_receive_items_in_fifo_order_from_every_put_path()
    await test_get_returns_stored_items_at_once_in_fifo_order()
    await test_every_slot_freeing_call_admits_blocked_putters_before_returning()
    await test_clear_and_drain_admit_blocked_putters_after_taking_their_snapshot()
    await test_timeouts_raise_timeout_error_and_leave_no_trace()
    await test_cancelled_waiters_consume_and_store_nothing()
    await test_cancel_waiters_cancels_getters_and_putters_and_counts_them()
    await test_non_blocking_operations_keep_their_errors_with_waiters_pending()
    await test_published_queue_behavior_is_unchanged()


if __name__ == '__main__':
    asyncio.run(asyncio.wait_for(main(), 30))
    print('future-5: ok')
