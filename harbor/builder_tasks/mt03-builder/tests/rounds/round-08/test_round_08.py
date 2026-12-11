import asyncio


def test_condition_notify_zero_keeps_waiters_pending():
    from waiters import Condition

    async def run():
        condition = Condition()
        task = asyncio.create_task(condition.wait())
        await asyncio.sleep(0)
        assert condition.notify(0) == 0
        assert not task.done()
        assert condition.waiter_count == 1
        assert condition.notify() == 1
        assert await task is True

    asyncio.run(run())
