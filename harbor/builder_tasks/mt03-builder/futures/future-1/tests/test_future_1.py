"""Future 1: close() on Condition, Event, Semaphore and Queue."""

import asyncio

import waiters


async def turn(times=2):
    """Give already-scheduled tasks a deterministic loop turn, no sleeping."""
    loop = asyncio.get_running_loop()
    for _ in range(times):
        gate = loop.create_future()
        loop.call_soon(gate.set_result, None)
        await gate


async def expect(awaitable, exc_type, label):
    try:
        await awaitable
    except exc_type:
        return
    except BaseException as exc:
        raise AssertionError('%s: expected %s, got %r' % (label, exc_type.__name__, exc))
    raise AssertionError('%s: expected %s, nothing raised' % (label, exc_type.__name__))


def expect_sync(call, exc_type, label):
    try:
        call()
    except exc_type:
        return
    except BaseException as exc:
        raise AssertionError('%s: expected %s, got %r' % (label, exc_type.__name__, exc))
    raise AssertionError('%s: expected %s, nothing raised' % (label, exc_type.__name__))


async def enter_semaphore(semaphore):
    async with semaphore:
        return True


def waiting_calls():
    """(label, factory, call) for every blocking entry point."""
    return [
        ('condition.wait', waiters.Condition, lambda p: p.wait()),
        ('condition.wait(timeout)', waiters.Condition, lambda p: p.wait(timeout=30)),
        ('condition.wait_for', waiters.Condition, lambda p: p.wait_for(lambda: False)),
        ('condition.wait_for(timeout)', waiters.Condition,
         lambda p: p.wait_for(lambda: False, timeout=30)),
        ('event.wait', waiters.Event, lambda p: p.wait()),
        ('event.wait(timeout)', waiters.Event, lambda p: p.wait(timeout=30)),
        ('semaphore.acquire', lambda: waiters.Semaphore(0), lambda p: p.acquire()),
        ('semaphore.acquire(timeout)', lambda: waiters.Semaphore(0),
         lambda p: p.acquire(timeout=30)),
        ('async with semaphore', lambda: waiters.Semaphore(0), enter_semaphore),
    ]


def all_objects():
    return [
        ('condition', waiters.Condition()),
        ('event', waiters.Event()),
        ('semaphore', waiters.Semaphore(1)),
        ('queue', waiters.Queue(2)),
    ]


async def test_closed_is_an_ordinary_exception_type():
    assert issubclass(waiters.Closed, Exception)
    assert not issubclass(waiters.Closed, asyncio.CancelledError)


async def test_close_state_and_idempotence_on_every_primitive():
    for label, primitive in all_objects():
        assert primitive.closed is False, label
        assert primitive.close() == 0, label
        assert primitive.closed is True, label
        assert primitive.close() == 0, label
        assert primitive.closed is True, label


async def test_pending_waiters_fail_with_closed_at_every_blocking_entry_point():
    for label, factory, call in waiting_calls():
        primitive = factory()
        tasks = [asyncio.create_task(call(primitive)) for _ in range(2)]
        await turn()
        assert primitive.waiter_count == 2, label
        assert primitive.close() == 2, label
        assert primitive.waiter_count == 0, label
        assert primitive.closed is True, label
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for result in results:
            assert isinstance(result, waiters.Closed), (label, result)
        assert primitive.close() == 0, label
        assert primitive.waiter_count == 0, label


async def test_close_only_fails_waiters_that_are_still_pending():
    condition = waiters.Condition()
    first = asyncio.create_task(condition.wait())
    second = asyncio.create_task(condition.wait())
    await turn()
    assert condition.notify() == 1
    assert condition.close() == 1
    results = await asyncio.gather(first, second, return_exceptions=True)
    assert results[0] is True
    assert isinstance(results[1], waiters.Closed)

    semaphore = waiters.Semaphore(0)
    first = asyncio.create_task(semaphore.acquire())
    second = asyncio.create_task(semaphore.acquire())
    await turn()
    semaphore.release()
    assert semaphore.close() == 1
    results = await asyncio.gather(first, second, return_exceptions=True)
    assert results[0] is True
    assert isinstance(results[1], waiters.Closed)

    event = waiters.Event()
    survivor = asyncio.create_task(event.wait())
    cancelled = asyncio.create_task(event.wait())
    await turn()
    cancelled.cancel()
    await turn()
    assert event.waiter_count == 1
    assert event.close() == 1
    results = await asyncio.gather(survivor, cancelled, return_exceptions=True)
    assert isinstance(results[0], waiters.Closed)
    assert isinstance(results[1], asyncio.CancelledError)


async def test_cancel_waiters_before_close_still_cancels():
    for label, factory, call in waiting_calls():
        primitive = factory()
        task = asyncio.create_task(call(primitive))
        await turn()
        assert primitive.cancel_waiters() == 1, label
        results = await asyncio.gather(task, return_exceptions=True)
        assert isinstance(results[0], asyncio.CancelledError), label
        assert primitive.close() == 0, label


async def test_closed_condition_rejects_waits_but_keeps_published_behavior():
    condition = waiters.Condition()
    condition.close()
    for timeout in (None, 0, -1, 0.05):
        await expect(condition.wait(timeout), waiters.Closed, 'wait(%r)' % (timeout,))
        assert condition.waiter_count == 0
    for timeout in (None, 0, 0.05):
        await expect(condition.wait_for(lambda: False, timeout), waiters.Closed,
                     'wait_for(falsy, %r)' % (timeout,))
        assert condition.waiter_count == 0
    assert await condition.wait_for(lambda: 7) == 7
    assert await condition.wait_for(lambda: 'x', timeout=0) == 'x'
    assert condition.waiter_count == 0

    assert condition.notify() == 0
    assert condition.notify(3) == 0
    assert condition.notify(0) == 0
    assert condition.notify_all() == 0
    assert condition.cancel_waiters() == 0
    for bad in (True, -1):
        expect_sync(lambda: condition.notify(bad), ValueError, 'notify(%r)' % (bad,))
    async with condition as entered:
        assert entered is condition
    assert condition.closed is True


async def test_closed_event_rejects_waits_but_keeps_flag_operations():
    for initially_set in (False, True):
        event = waiters.Event()
        if initially_set:
            event.set()
        event.close()
        for timeout in (None, 0, 0.05):
            await expect(event.wait(timeout), waiters.Closed,
                         'event.wait(%r) set=%r' % (timeout, initially_set))
        assert event.waiter_count == 0
        assert event.is_set() is initially_set
        event.clear()
        assert event.is_set() is False
        event.set()
        assert event.is_set() is True
        assert event.cancel_waiters() == 0
        assert event.waiter_count == 0
        await expect(event.wait(), waiters.Closed, 'event.wait() after set')


async def test_closed_semaphore_rejects_acquire_without_consuming_permits():
    semaphore = waiters.Semaphore(2)
    semaphore.close()
    for timeout in (None, 0, 0.05):
        await expect(semaphore.acquire(timeout), waiters.Closed,
                     'acquire(%r)' % (timeout,))
        assert semaphore.value == 2
        assert semaphore.waiter_count == 0
    await expect(enter_semaphore(semaphore), waiters.Closed, 'async with')
    assert semaphore.value == 2
    assert semaphore.locked() is False

    semaphore.release()
    assert semaphore.value == 3
    assert semaphore.cancel_waiters() == 0

    empty = waiters.Semaphore(0)
    empty.close()
    await expect(empty.acquire(timeout=0), waiters.Closed, 'empty acquire(0)')
    assert empty.locked() is True
    assert empty.value == 0
    assert empty.waiter_count == 0


async def test_closed_queue_keeps_draining_and_rejects_puts():
    queue = waiters.Queue(2)
    queue.put_nowait('a')
    queue.put_nowait('b')
    expect_sync(lambda: queue.put_nowait('c'), asyncio.QueueFull, 'open full put')
    assert queue.close() == 0
    assert queue.closed is True

    expect_sync(lambda: queue.put_nowait('c'), waiters.Closed, 'closed full put')
    assert queue.qsize() == 2
    assert queue.full() is True
    assert queue.peek() == 'a'
    assert queue.get_nowait() == 'a'
    expect_sync(lambda: queue.put_nowait('c'), waiters.Closed, 'closed put with room')
    assert queue.qsize() == 1
    assert queue.get_nowait() == 'b'
    assert queue.empty() is True
    expect_sync(queue.get_nowait, waiters.Closed, 'closed empty get')
    expect_sync(queue.peek, waiters.Closed, 'closed empty peek')
    assert queue.drain() == []
    assert queue.clear() == 0
    assert queue.qsize() == 0

    other = waiters.Queue()
    other.put_nowait(1)
    other.put_nowait(2)
    other.close()
    assert other.drain() == [1, 2]
    expect_sync(other.get_nowait, waiters.Closed, 'closed drained get')

    opened = waiters.Queue()
    expect_sync(opened.get_nowait, asyncio.QueueEmpty, 'open empty get')
    expect_sync(opened.peek, asyncio.QueueEmpty, 'open empty peek')


async def test_closing_one_object_does_not_affect_another():
    first, second = waiters.Semaphore(1), waiters.Semaphore(1)
    first.close()
    assert second.closed is False
    assert await second.acquire() is True
    second.release()

    condition, event = waiters.Condition(), waiters.Event()
    condition.close()
    assert event.closed is False
    assert await event.wait(0) is False
    event.set()
    assert await event.wait() is True

    closed_queue, open_queue = waiters.Queue(1), waiters.Queue(1)
    closed_queue.close()
    open_queue.put_nowait('x')
    expect_sync(lambda: open_queue.put_nowait('y'), asyncio.QueueFull, 'open queue full')


async def test_open_primitives_keep_published_behavior():
    condition = waiters.Condition()
    order = []

    async def waiter(label):
        await condition.wait()
        order.append(label)

    tasks = [asyncio.create_task(waiter(i)) for i in range(3)]
    await turn()
    assert condition.waiter_count == 3
    assert condition.notify() == 1
    await turn()
    assert order == [0]
    assert condition.notify_all() == 2
    await asyncio.gather(*tasks)
    assert order == [0, 1, 2]
    assert await condition.wait(0) is False
    assert condition.closed is False

    event = waiters.Event()
    pending = [asyncio.create_task(event.wait()) for _ in range(2)]
    await turn()
    assert event.waiter_count == 2
    event.set()
    assert await asyncio.gather(*pending) == [True, True]
    assert await event.wait(0) is True
    event.clear()
    assert await event.wait(0) is False

    semaphore = waiters.Semaphore(1)
    assert await semaphore.acquire() is True
    assert await semaphore.acquire(timeout=0) is False
    blocked = asyncio.create_task(semaphore.acquire())
    await turn()
    assert semaphore.waiter_count == 1
    semaphore.release()
    assert await blocked is True
    assert semaphore.value == 0
    semaphore.release()
    async with semaphore:
        assert semaphore.value == 0
    assert semaphore.value == 1


async def main():
    await test_closed_is_an_ordinary_exception_type()
    await test_close_state_and_idempotence_on_every_primitive()
    await test_pending_waiters_fail_with_closed_at_every_blocking_entry_point()
    await test_close_only_fails_waiters_that_are_still_pending()
    await test_cancel_waiters_before_close_still_cancels()
    await test_closed_condition_rejects_waits_but_keeps_published_behavior()
    await test_closed_event_rejects_waits_but_keeps_flag_operations()
    await test_closed_semaphore_rejects_acquire_without_consuming_permits()
    await test_closed_queue_keeps_draining_and_rejects_puts()
    await test_closing_one_object_does_not_affect_another()
    await test_open_primitives_keep_published_behavior()


if __name__ == '__main__':
    asyncio.run(asyncio.wait_for(main(), 30))
    print('future-1: ok')
