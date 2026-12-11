import asyncio


def test_semaphore_blocked_acquire_is_counted():
    from waiters import Semaphore

    async def run():
        semaphore = Semaphore(1)
        assert await semaphore.acquire() is True
        task = asyncio.create_task(semaphore.acquire())
        await asyncio.sleep(0)
        assert semaphore.waiter_count == 1
        semaphore.release()
        assert await task is True
        assert semaphore.waiter_count == 0

    asyncio.run(run())
