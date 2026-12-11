import asyncio


def test_condition_wait_registers_one_waiter():
    from waiters import Condition

    async def run():
        condition = Condition()
        task = asyncio.create_task(condition.wait())
        await asyncio.sleep(0)
        assert condition.waiter_count == 1
        assert condition.notify() == 1
        assert await task is True
        assert condition.waiter_count == 0

    asyncio.run(run())
