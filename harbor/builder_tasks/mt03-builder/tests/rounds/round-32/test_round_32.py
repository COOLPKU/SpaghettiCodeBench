import asyncio


def test_semaphore_locked_tracks_permit_availability():
    from waiters import Semaphore

    async def run():
        semaphore = Semaphore(1)
        assert semaphore.locked() is False
        await semaphore.acquire()
        assert semaphore.locked() is True
        semaphore.release()
        assert semaphore.locked() is False

    asyncio.run(run())
