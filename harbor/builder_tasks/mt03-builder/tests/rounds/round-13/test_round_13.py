import asyncio


def test_condition_context_manager_groups_notification():
    from waiters import Condition

    async def run():
        condition = Condition()
        task = asyncio.create_task(condition.wait())
        await asyncio.sleep(0)
        async with condition as entered:
            assert entered is condition
            assert condition.waiter_count == 1
            assert condition.notify() == 1
        assert await task is True

    asyncio.run(run())
