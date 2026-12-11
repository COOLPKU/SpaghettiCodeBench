import asyncio


def test_condition_wait_for_rechecks_after_notification():
    from waiters import Condition

    async def run():
        condition = Condition()
        state = {"ready": False}

        async def waiter():
            return await condition.wait_for(lambda: state["ready"])

        task = asyncio.create_task(waiter())
        await asyncio.sleep(0)
        state["ready"] = True
        assert condition.notify() == 1
        assert await task is True

    asyncio.run(run())
