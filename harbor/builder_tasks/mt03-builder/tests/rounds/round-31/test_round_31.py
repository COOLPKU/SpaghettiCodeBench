import asyncio


def test_semaphore_context_manager_releases_permit():
    from waiters import Semaphore

    async def run():
        semaphore = Semaphore(1)
        async with semaphore as held:
            assert held is semaphore
            assert semaphore.value == 0
        assert semaphore.value == 1

    asyncio.run(run())
