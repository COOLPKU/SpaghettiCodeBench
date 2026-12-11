import asyncio


def test_condition_zero_timeout_returns_false_without_retaining_waiter():
    from waiters import Condition

    async def run():
        condition = Condition()
        assert await condition.wait(0) is False
        assert condition.waiter_count == 0

    asyncio.run(run())
