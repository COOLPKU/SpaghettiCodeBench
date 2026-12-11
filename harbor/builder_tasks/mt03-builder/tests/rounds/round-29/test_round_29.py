import asyncio


def test_semaphore_zero_timeout_fails_without_waiting():
    from waiters import Semaphore

    async def run():
        semaphore = Semaphore(0)
        assert await semaphore.acquire(0) is False
        assert semaphore.waiter_count == 0
        assert semaphore.value == 0

    asyncio.run(run())
