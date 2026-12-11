import asyncio


def test_condition_wait_for_returns_current_predicate_on_timeout():
    from waiters import Condition

    async def run():
        condition = Condition()
        result = await condition.wait_for(lambda: False, timeout=0)
        assert result is False
        assert condition.waiter_count == 0

    asyncio.run(run())
