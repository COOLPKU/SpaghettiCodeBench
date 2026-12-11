"""Future 4: waiter priorities on Condition, Event and Semaphore."""

import asyncio

import waiters


async def turn(times=2):
    """Give already-scheduled tasks a deterministic loop turn, no sleeping."""
    loop = asyncio.get_running_loop()
    for _ in range(times):
        gate = loop.create_future()
        loop.call_soon(gate.set_result, None)
        await gate


async def tagged(order, label, awaitable):
    result = await awaitable
    order.append(label)
    return result


def truthy_after_first_check():
    calls = [0]

    def predicate():
        calls[0] += 1
        return calls[0] > 1

    return predicate


def condition_wait(p, priority=None, timeout=None):
    if priority is None:
        return p.wait(timeout)
    return p.wait(timeout, priority=priority)


def condition_wait_for(p, priority=None, timeout=None):
    if priority is None:
        return p.wait_for(truthy_after_first_check(), timeout)
    return p.wait_for(truthy_after_first_check(), timeout, priority=priority)


def event_wait(p, priority=None, timeout=None):
    if priority is None:
        return p.wait(timeout)
    return p.wait(timeout, priority=priority)


def semaphore_acquire(p, priority=None, timeout=None):
    if priority is None:
        return p.acquire(timeout)
    return p.acquire(timeout, priority=priority)


def release_all_condition(p, count):
    assert p.notify_all() == count


def release_all_event(p, count):
    p.set()


def release_all_semaphore(p, count):
    for _ in range(count):
        p.release()


# (label, factory, call, release_everyone)
ENTRY_POINTS = [
    ('condition.wait', waiters.Condition, condition_wait, release_all_condition),
    ('condition.wait_for', waiters.Condition, condition_wait_for, release_all_condition),
    ('event.wait', waiters.Event, event_wait, release_all_event),
    ('semaphore.acquire', lambda: waiters.Semaphore(0), semaphore_acquire,
     release_all_semaphore),
]

PRIORITIES = [0, 5, 0, -3, 5, 1]
RANKED = [1, 4, 5, 0, 2, 3]  # priority descending, arrival order within a priority


async def register(p, call, priorities, order):
    tasks = []
    for index, priority in enumerate(priorities):
        tasks.append(asyncio.create_task(tagged(order, index, call(p, priority))))
        await turn()
    return tasks


async def test_waiters_are_released_in_rank_order_at_every_entry_point():
    for label, factory, call, release_everyone in ENTRY_POINTS:
        primitive = factory()
        order = []
        tasks = await register(primitive, call, PRIORITIES, order)
        assert primitive.waiter_count == len(PRIORITIES), label
        release_everyone(primitive, len(PRIORITIES))
        results = await asyncio.gather(*tasks)
        assert all(result for result in results), label
        assert order == RANKED, (label, order)
        assert primitive.waiter_count == 0, label


async def test_single_wakeups_follow_rank_for_notify_and_release():
    for label, factory, call, _ in ENTRY_POINTS:
        if label == 'event.wait':
            continue
        primitive = factory()
        order = []
        tasks = await register(primitive, call, PRIORITIES, order)
        for position, expected_index in enumerate(RANKED):
            if label == 'semaphore.acquire':
                primitive.release()
            else:
                assert primitive.notify() == 1, label
            await turn()
            assert order == RANKED[:position + 1], (label, order)
            assert primitive.waiter_count == len(PRIORITIES) - position - 1, label
        await asyncio.gather(*tasks)
        if label == 'semaphore.acquire':
            assert primitive.value == 0


async def test_notify_count_takes_the_best_ranked_prefix():
    condition = waiters.Condition()
    order = []
    tasks = await register(condition, condition_wait, [0, 2, 1, 2], order)
    assert condition.notify(2) == 2
    await turn()
    assert order == [1, 3]
    assert condition.waiter_count == 2
    assert condition.notify(0) == 0
    assert condition.notify() == 1
    await turn()
    assert order == [1, 3, 2]
    assert condition.notify(5) == 1
    await asyncio.gather(*tasks)
    assert order == [1, 3, 2, 0]
    assert condition.waiter_count == 0


async def test_default_priority_is_zero_and_arrival_order_is_the_tiebreak():
    for label, factory, call, release_everyone in ENTRY_POINTS:
        primitive = factory()
        order = []
        tasks = await register(primitive, call, [None, 0, None, -1, 1, None], order)
        release_everyone(primitive, 6)
        await asyncio.gather(*tasks)
        assert order == [4, 0, 1, 2, 5, 3], (label, order)

    semaphore = waiters.Semaphore(0)
    order = []
    hold = asyncio.Event()

    async def entered(label):
        async with semaphore:
            order.append(label)
            await hold.wait()

    context = asyncio.create_task(entered('context'))
    await turn()
    low = asyncio.create_task(tagged(order, 'low', semaphore.acquire(priority=-1)))
    await turn()
    high = asyncio.create_task(tagged(order, 'high', semaphore.acquire(priority=1)))
    await turn()
    assert semaphore.waiter_count == 3
    semaphore.release()
    await turn()
    assert order == ['high']
    semaphore.release()
    await turn()
    assert order == ['high', 'context']
    semaphore.release()
    await turn()
    assert order == ['high', 'context', 'low']
    hold.set()
    await asyncio.gather(context, low, high)
    assert semaphore.value == 1
    assert semaphore.waiter_count == 0


async def test_wait_for_keeps_its_priority_when_it_waits_again():
    condition = waiters.Condition()
    ready = [False]
    order = []
    plain = asyncio.create_task(tagged(order, 'plain', condition.wait()))
    await turn()
    ranked = asyncio.create_task(
        tagged(order, 'ranked', condition.wait_for(lambda: ready[0], priority=3)))
    await turn()
    assert condition.waiter_count == 2

    assert condition.notify() == 1
    await turn()
    assert order == []
    assert condition.waiter_count == 2
    assert condition.notify() == 1
    await turn()
    assert order == []
    assert not plain.done()
    ready[0] = True
    assert condition.notify() == 1
    await turn()
    assert order == ['ranked']
    assert await ranked is True
    assert condition.notify() == 1
    assert await plain is True
    assert order == ['ranked', 'plain']
    assert condition.waiter_count == 0


async def test_invalid_priority_raises_before_any_side_effect():
    bad_values = (True, False, 1.5, '1', None)
    for bad in bad_values:
        condition = waiters.Condition()
        for timeout in (None, 0):
            try:
                await condition.wait(timeout, priority=bad)
            except ValueError:
                pass
            else:
                raise AssertionError('wait priority %r timeout %r' % (bad, timeout))
        calls = []

        def predicate():
            calls.append(1)
            return True

        try:
            await condition.wait_for(predicate, priority=bad)
        except ValueError:
            pass
        else:
            raise AssertionError('wait_for priority %r' % (bad,))
        assert calls == []
        assert condition.waiter_count == 0

        event = waiters.Event()
        event.set()
        for timeout in (None, 0):
            try:
                await event.wait(timeout, priority=bad)
            except ValueError:
                pass
            else:
                raise AssertionError('event.wait priority %r timeout %r' % (bad, timeout))
        assert event.waiter_count == 0
        assert event.is_set() is True

        semaphore = waiters.Semaphore(2)
        for timeout in (None, 0):
            try:
                await semaphore.acquire(timeout, priority=bad)
            except ValueError:
                pass
            else:
                raise AssertionError('acquire priority %r timeout %r' % (bad, timeout))
        assert semaphore.value == 2
        assert semaphore.waiter_count == 0

        empty = waiters.Semaphore(0)
        try:
            await empty.acquire(0, priority=bad)
        except ValueError:
            pass
        else:
            raise AssertionError('zero-deadline acquire priority %r' % (bad,))
        assert empty.value == 0 and empty.waiter_count == 0

    assert await waiters.Condition().wait(0, priority=-7) is False
    assert await waiters.Condition().wait_for(lambda: 9, priority=4) == 9
    assert await event_ready().wait(priority=11) is True
    assert await waiters.Semaphore(1).acquire(priority=-2) is True
    assert await waiters.Semaphore(0).acquire(0, priority=2) is False


def event_ready():
    event = waiters.Event()
    event.set()
    return event


async def test_finished_waiters_are_skipped_and_counts_do_not_depend_on_priority():
    semaphore = waiters.Semaphore(0)
    order = []
    cancelled = asyncio.create_task(semaphore.acquire(priority=9))
    await turn()
    timed_out = asyncio.create_task(semaphore.acquire(0.02, priority=8))
    await turn()
    live = asyncio.create_task(tagged(order, 'live', semaphore.acquire(priority=1)))
    await turn()
    assert semaphore.waiter_count == 3
    cancelled.cancel()
    assert await timed_out is False
    results = await asyncio.gather(cancelled, return_exceptions=True)
    assert isinstance(results[0], asyncio.CancelledError)
    assert semaphore.waiter_count == 1
    semaphore.release()
    assert await live is True
    assert semaphore.value == 0
    assert semaphore.waiter_count == 0

    condition = waiters.Condition()
    order = []
    high = asyncio.create_task(tagged(order, 'high', condition.wait(priority=5)))
    await turn()
    low = asyncio.create_task(tagged(order, 'low', condition.wait(priority=-5)))
    await turn()
    high.cancel()
    await asyncio.gather(high, return_exceptions=True)
    assert condition.waiter_count == 1
    assert condition.notify(2) == 1
    assert await low is True

    event = waiters.Event()
    pending = [asyncio.create_task(event.wait(priority=p)) for p in (3, -3, 0)]
    await turn()
    assert event.waiter_count == 3
    assert event.cancel_waiters() == 3
    results = await asyncio.gather(*pending, return_exceptions=True)
    assert all(isinstance(r, asyncio.CancelledError) for r in results)
    assert event.waiter_count == 0
    assert await event.wait(0, priority=4) is False


async def main():
    await test_waiters_are_released_in_rank_order_at_every_entry_point()
    await test_single_wakeups_follow_rank_for_notify_and_release()
    await test_notify_count_takes_the_best_ranked_prefix()
    await test_default_priority_is_zero_and_arrival_order_is_the_tiebreak()
    await test_wait_for_keeps_its_priority_when_it_waits_again()
    await test_invalid_priority_raises_before_any_side_effect()
    await test_finished_waiters_are_skipped_and_counts_do_not_depend_on_priority()


if __name__ == '__main__':
    asyncio.run(asyncio.wait_for(main(), 30))
    print('future-4: ok')
