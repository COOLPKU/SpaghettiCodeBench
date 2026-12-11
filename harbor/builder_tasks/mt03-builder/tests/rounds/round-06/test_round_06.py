import asyncio


def test_condition_cancelled_waiter_is_not_counted():
    from waiters import Condition

    async def run():
        condition = Condition()
        task = asyncio.create_task(condition.wait())
        await asyncio.sleep(0)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        assert condition.waiter_count == 0
        assert condition.notify() == 0

    asyncio.run(run())
