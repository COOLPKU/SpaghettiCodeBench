import asyncio


def test_semaphore_release_hands_permit_to_oldest_waiter():
    from waiters import Semaphore

    async def run():
        semaphore = Semaphore(1)
        assert await semaphore.acquire() is True
        first = asyncio.create_task(semaphore.acquire())
        second = asyncio.create_task(semaphore.acquire())
        await asyncio.sleep(0)
        assert semaphore.waiter_count == 2
        semaphore.release()
        assert await first is True
        assert not second.done()
        semaphore.release()
        assert await second is True
        assert semaphore.value == 0

    asyncio.run(run())
