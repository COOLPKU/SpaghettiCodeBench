import asyncio


def test_semaphore_release_without_waiters_restores_permit():
    from waiters import Semaphore

    async def run():
        semaphore = Semaphore(0)
        semaphore.release()
        assert semaphore.value == 1
        assert await semaphore.acquire() is True
        assert semaphore.value == 0

    asyncio.run(run())
