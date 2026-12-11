import asyncio


def test_semaphore_starts_with_requested_permits():
    from waiters import Semaphore

    async def run():
        semaphore = Semaphore(2)
        assert semaphore.value == 2
        assert await semaphore.acquire() is True
        assert semaphore.value == 1
        assert await semaphore.acquire() is True
        assert semaphore.value == 0

    asyncio.run(run())
