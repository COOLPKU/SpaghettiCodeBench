import asyncio


def test_condition_wait_for_returns_ready_predicate_value():
    from waiters import Condition

    async def run():
        condition = Condition()
        assert await condition.wait_for(lambda: 4) == 4
        assert condition.waiter_count == 0

    asyncio.run(run())
