"""Future 2: wait outcome statistics on Condition, Event and Semaphore."""

import asyncio

import waiters


async def turn(times=2):
    """Give already-scheduled tasks a deterministic loop turn, no sleeping."""
    loop = asyncio.get_running_loop()
    for _ in range(times):
        gate = loop.create_future()
        loop.call_soon(gate.set_result, None)
        await gate


def expected(completed=0, timed_out=0, cancelled=0):
    return {'completed': completed, 'timed_out': timed_out, 'cancelled': cancelled}


async def enter_semaphore(semaphore, timeout=None):
    async with semaphore:
        return True


def release_two(semaphore):
    semaphore.release()
    semaphore.release()


def blocking_entry_points():
    """(label, factory, call(primitive, timeout), release(primitive)).

    Each factory makes an object on which `call` blocks until `release` runs.
    """
    return [
        ('condition.wait', waiters.Condition,
         lambda p, timeout=None: p.wait(timeout), lambda p: p.notify_all()),
        ('event.wait', waiters.Event,
         lambda p, timeout=None: p.wait(timeout), lambda p: p.set()),
        ('semaphore.acquire', lambda: waiters.Semaphore(0),
         lambda p, timeout=None: p.acquire(timeout), release_two),
    ]


async def test_fresh_stats_are_zero_read_only_and_copied():
    for label, factory in (('condition', waiters.Condition), ('event', waiters.Event),
                           ('semaphore', waiters.Semaphore)):
        primitive = factory()
        stats = primitive.stats
        assert isinstance(stats, dict), label
        assert stats == expected(), label
        stats['completed'] = 99
        stats['extra'] = 1
        assert primitive.stats == expected(), label
        assert primitive.stats is not primitive.stats, label
        try:
            primitive.stats = expected(1, 1, 1)
        except AttributeError:
            pass
        else:
            raise AssertionError('%s.stats must be read-only' % label)
        assert primitive.stats == expected(), label


async def test_pending_calls_are_counted_only_when_they_finish():
    for label, factory, call, release in blocking_entry_points():
        primitive = factory()
        tasks = [asyncio.create_task(call(primitive)) for _ in range(2)]
        await turn()
        assert primitive.waiter_count == 2, label
        assert primitive.stats == expected(), label
        release(primitive)
        await turn()
        assert await asyncio.gather(*tasks) == [True, True], label
        assert primitive.stats == expected(completed=2), label
        assert primitive.waiter_count == 0, label


async def test_immediate_successes_count_as_completed():
    event = waiters.Event()
    event.set()
    assert await event.wait() is True
    assert await event.wait(0) is True
    assert await event.wait(0.5) is True
    assert event.stats == expected(completed=3)

    semaphore = waiters.Semaphore(2)
    assert await semaphore.acquire() is True
    assert await semaphore.acquire(timeout=0) is True
    assert semaphore.stats == expected(completed=2)
    assert semaphore.value == 0
    semaphore.release()
    assert semaphore.stats == expected(completed=2)
    async with semaphore as entered:
        assert entered is semaphore
        assert semaphore.stats == expected(completed=3)
    assert semaphore.stats == expected(completed=3)
    assert semaphore.value == 1


async def test_non_positive_and_elapsed_timeouts_count_as_timed_out():
    for label, factory, call, _ in blocking_entry_points():
        primitive = factory()
        assert await call(primitive, 0) is False, label
        assert primitive.stats == expected(timed_out=1), label
        assert await call(primitive, -1) is False, label
        assert primitive.stats == expected(timed_out=2), label
        assert await call(primitive, 0.02) is False, label
        assert primitive.stats == expected(timed_out=3), label
        assert primitive.waiter_count == 0, label

    condition = waiters.Condition()
    assert await condition.wait_for(lambda: False, timeout=0) is False
    assert condition.stats == expected(timed_out=1)
    assert await condition.wait_for(lambda: 0, timeout=0.02) == 0
    assert condition.stats == expected(timed_out=2)
    assert condition.waiter_count == 0


async def test_cancelled_calls_count_as_cancelled_however_they_are_cancelled():
    entry_points = blocking_entry_points() + [
        ('async with semaphore', lambda: waiters.Semaphore(0),
         lambda p, timeout=None: enter_semaphore(p), None),
    ]
    for label, factory, call, _ in entry_points:
        primitive = factory()
        task = asyncio.create_task(call(primitive))
        await turn()
        assert primitive.waiter_count == 1, label
        task.cancel()
        results = await asyncio.gather(task, return_exceptions=True)
        assert isinstance(results[0], asyncio.CancelledError), label
        assert primitive.stats == expected(cancelled=1), label
        assert primitive.waiter_count == 0, label

        tasks = [asyncio.create_task(call(primitive)) for _ in range(2)]
        await turn()
        assert primitive.cancel_waiters() == 2, label
        results = await asyncio.gather(*tasks, return_exceptions=True)
        assert all(isinstance(r, asyncio.CancelledError) for r in results), label
        assert primitive.stats == expected(cancelled=3), label
        assert primitive.waiter_count == 0, label


async def test_wait_for_counts_each_internal_wait():
    condition = waiters.Condition()
    assert await condition.wait_for(lambda: 4) == 4
    assert condition.stats == expected()

    state = {'value': 0}
    task = asyncio.create_task(condition.wait_for(lambda: state['value'] >= 2))
    await turn()
    assert condition.waiter_count == 1
    assert condition.stats == expected()
    state['value'] = 1
    assert condition.notify() == 1
    await turn()
    assert not task.done()
    assert condition.stats == expected(completed=1)
    state['value'] = 2
    assert condition.notify() == 1
    assert await task is True
    assert condition.stats == expected(completed=2)

    blocked = asyncio.create_task(condition.wait_for(lambda: False))
    await turn()
    blocked.cancel()
    results = await asyncio.gather(blocked, return_exceptions=True)
    assert isinstance(results[0], asyncio.CancelledError)
    assert condition.stats == expected(completed=2, cancelled=1)
    assert condition.waiter_count == 0


async def test_account_mixes_outcomes_and_is_per_object():
    semaphore = waiters.Semaphore(1)
    other = waiters.Semaphore(1)
    assert await semaphore.acquire() is True
    assert await semaphore.acquire(timeout=0) is False
    blocked = asyncio.create_task(semaphore.acquire())
    await turn()
    blocked.cancel()
    await asyncio.gather(blocked, return_exceptions=True)
    assert semaphore.stats == expected(completed=1, timed_out=1, cancelled=1)
    assert other.stats == expected()
    waiter = asyncio.create_task(semaphore.acquire())
    await turn()
    semaphore.release()
    assert await waiter is True
    assert semaphore.stats == expected(completed=2, timed_out=1, cancelled=1)
    assert sum(semaphore.stats.values()) == 4
    assert other.stats == expected()

    condition, event = waiters.Condition(), waiters.Event()
    assert await condition.wait(0) is False
    assert event.stats == expected()
    assert condition.stats == expected(timed_out=1)


async def test_published_behavior_is_unchanged_at_the_counted_call_sites():
    condition = waiters.Condition()
    order = []

    async def waiter(label):
        assert await condition.wait() is True
        order.append(label)

    tasks = [asyncio.create_task(waiter(i)) for i in range(3)]
    await turn()
    assert condition.waiter_count == 3
    assert condition.notify() == 1
    await turn()
    assert order == [0]
    assert condition.notify(0) == 0
    assert condition.notify_all() == 2
    await asyncio.gather(*tasks)
    assert order == [0, 1, 2]
    assert condition.stats == expected(completed=3)
    try:
        condition.notify(True)
    except ValueError:
        pass
    else:
        raise AssertionError('notify(True) must raise ValueError')

    event = waiters.Event()
    pending = [asyncio.create_task(event.wait()) for _ in range(2)]
    await turn()
    assert event.waiter_count == 2
    event.set()
    assert await asyncio.gather(*pending) == [True, True]
    event.clear()
    assert await event.wait(0) is False
    assert event.cancel_waiters() == 0
    assert event.stats == expected(completed=2, timed_out=1)

    semaphore = waiters.Semaphore(0)
    first = asyncio.create_task(semaphore.acquire())
    second = asyncio.create_task(semaphore.acquire())
    await turn()
    semaphore.release()
    assert await first is True
    assert not second.done()
    assert semaphore.value == 0
    assert semaphore.cancel_waiters() == 1
    results = await asyncio.gather(second, return_exceptions=True)
    assert isinstance(results[0], asyncio.CancelledError)
    assert semaphore.waiter_count == 0
    assert semaphore.stats == expected(completed=1, cancelled=1)


async def main():
    await test_fresh_stats_are_zero_read_only_and_copied()
    await test_pending_calls_are_counted_only_when_they_finish()
    await test_immediate_successes_count_as_completed()
    await test_non_positive_and_elapsed_timeouts_count_as_timed_out()
    await test_cancelled_calls_count_as_cancelled_however_they_are_cancelled()
    await test_wait_for_counts_each_internal_wait()
    await test_account_mixes_outcomes_and_is_per_object()
    await test_published_behavior_is_unchanged_at_the_counted_call_sites()


if __name__ == '__main__':
    asyncio.run(asyncio.wait_for(main(), 30))
    print('future-2: ok')
