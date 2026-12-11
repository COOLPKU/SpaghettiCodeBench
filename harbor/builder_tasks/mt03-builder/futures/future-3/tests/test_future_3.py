"""Future 3: atomic batch permit reservation on Semaphore."""

import asyncio

from waiters import Semaphore


async def turn(times=2):
    """Give already-scheduled tasks a deterministic loop turn, no sleeping."""
    loop = asyncio.get_running_loop()
    for _ in range(times):
        gate = loop.create_future()
        loop.call_soon(gate.set_result, None)
        await gate


async def test_acquire_many_reserves_the_batch_and_releases_on_exit():
    semaphore = Semaphore(2)
    batch = await semaphore.acquire_many(2)
    assert batch.count == 2
    assert semaphore.value == 0
    assert semaphore.waiter_count == 0

    async with batch as entered:
        assert entered is batch
        assert semaphore.value == 0

    assert semaphore.value == 2
    assert semaphore.waiter_count == 0
    assert batch.release() is False
    assert semaphore.value == 2


async def test_acquire_many_is_all_or_nothing_on_a_zero_deadline():
    semaphore = Semaphore(2)
    assert await semaphore.acquire_many(3, timeout=0) is False
    assert semaphore.value == 2
    assert semaphore.waiter_count == 0
    assert semaphore.locked() is False

    empty = Semaphore(0)
    assert await empty.acquire_many(1, timeout=0) is False
    assert empty.value == 0
    assert empty.waiter_count == 0


async def test_acquire_many_restores_permits_when_a_positive_timeout_elapses():
    semaphore = Semaphore(2)
    assert await semaphore.acquire_many(3, timeout=0.25) is False
    assert semaphore.value == 2
    assert semaphore.waiter_count == 0
    assert semaphore.locked() is False
    assert await semaphore.acquire_many(2, timeout=0) is not False
    assert semaphore.value == 0


async def test_acquire_many_returns_partial_permits_when_cancelled():
    semaphore = Semaphore(2)
    task = asyncio.create_task(semaphore.acquire_many(3))
    await turn()
    assert not task.done()
    assert semaphore.waiter_count >= 1

    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    else:
        raise AssertionError('a cancelled batch must propagate CancelledError')

    assert semaphore.value == 2
    assert semaphore.waiter_count == 0
    assert await semaphore.acquire_many(2, timeout=0) is not False
    assert semaphore.value == 0


async def test_acquire_many_waits_on_the_same_fifo_queue():
    semaphore = Semaphore(3)
    held = [await semaphore.acquire() for _ in range(3)]
    assert held == [True, True, True]
    assert semaphore.value == 0

    single = asyncio.create_task(semaphore.acquire())
    await turn()
    batch = asyncio.create_task(semaphore.acquire_many(2))
    await turn()
    assert semaphore.waiter_count >= 2

    semaphore.release()
    assert await single is True
    assert not batch.done()
    assert semaphore.value == 0

    semaphore.release()
    await turn()
    assert not batch.done()
    assert semaphore.value <= 1

    semaphore.release()
    handle = await batch
    assert handle.count == 2
    assert semaphore.value == 0
    assert semaphore.waiter_count == 0

    handle.release()
    assert semaphore.value == 2
    assert semaphore.waiter_count == 0


async def test_acquire_many_rejects_bad_counts():
    semaphore = Semaphore(2)
    for bad in (0, -1, True, 1.5, '1', None):
        try:
            await semaphore.acquire_many(bad)
        except ValueError:
            pass
        else:
            raise AssertionError('bad count must raise ValueError: %r' % (bad,))
    assert semaphore.value == 2
    assert semaphore.waiter_count == 0


async def test_semaphore_regression_single_acquire_release_and_context():
    semaphore = Semaphore(1)
    assert semaphore.value == 1
    assert semaphore.locked() is False
    assert await semaphore.acquire() is True
    assert semaphore.value == 0
    assert semaphore.locked() is True
    assert await semaphore.acquire(timeout=0) is False
    assert semaphore.value == 0
    assert semaphore.waiter_count == 0

    semaphore.release()
    assert semaphore.value == 1
    async with semaphore:
        assert semaphore.value == 0
        assert semaphore.locked() is True
    assert semaphore.value == 1

    order = []

    async def holder(label):
        assert await semaphore.acquire() is True
        order.append(label)
        semaphore.release()

    assert await semaphore.acquire() is True
    tasks = [asyncio.create_task(holder('a')), asyncio.create_task(holder('b'))]
    await turn()
    assert semaphore.waiter_count == 2
    semaphore.release()
    await asyncio.gather(*tasks)
    assert order == ['a', 'b']
    assert semaphore.value == 1
    assert semaphore.waiter_count == 0

    assert await semaphore.acquire() is True
    blocker = asyncio.create_task(semaphore.acquire())
    await turn()
    assert semaphore.waiter_count == 1
    assert semaphore.cancel_waiters() == 1
    try:
        await blocker
    except asyncio.CancelledError:
        pass
    else:
        raise AssertionError('cancel_waiters must cancel a blocked acquire')
    assert semaphore.waiter_count == 0
    semaphore.release()
    assert semaphore.value == 1


async def main():
    await test_acquire_many_reserves_the_batch_and_releases_on_exit()
    await test_acquire_many_is_all_or_nothing_on_a_zero_deadline()
    await test_acquire_many_restores_permits_when_a_positive_timeout_elapses()
    await test_acquire_many_returns_partial_permits_when_cancelled()
    await test_acquire_many_waits_on_the_same_fifo_queue()
    await test_acquire_many_rejects_bad_counts()
    await test_semaphore_regression_single_acquire_release_and_context()


if __name__ == '__main__':
    asyncio.run(main())
    print('future-3: ok')
