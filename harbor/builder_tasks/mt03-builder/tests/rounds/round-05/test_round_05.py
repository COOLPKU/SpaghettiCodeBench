import asyncio


def test_condition_notify_all_releases_every_waiter():
    from waiters import Condition

    async def run():
        condition = Condition()
        tasks = [asyncio.create_task(condition.wait()) for _ in range(3)]
        await asyncio.sleep(0)
        assert condition.notify_all() == 3
        assert await asyncio.gather(*tasks) == [True, True, True]
        assert condition.waiter_count == 0

    asyncio.run(run())
