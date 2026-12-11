import asyncio


def test_semaphore_cancel_waiters_cancels_blocked_acquisitions():
    from waiters import Semaphore

    async def run():
        semaphore = Semaphore(0)
        tasks = [asyncio.create_task(semaphore.acquire()) for _ in range(2)]
        await asyncio.sleep(0)
        assert semaphore.cancel_waiters() == 2
        for task in tasks:
            try:
                await task
            except asyncio.CancelledError:
                pass
        assert semaphore.waiter_count == 0
        assert semaphore.value == 0

    asyncio.run(run())
