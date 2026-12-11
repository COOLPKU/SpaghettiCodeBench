import asyncio


def test_condition_notify_wakes_exactly_one():
    from waiters import Condition

    async def run():
        condition = Condition()
        first = asyncio.create_task(condition.wait())
        second = asyncio.create_task(condition.wait())
        await asyncio.sleep(0)
        assert condition.notify() == 1
        assert await first is True
        assert not second.done()
        assert condition.notify() == 1
        assert await second is True

    asyncio.run(run())
