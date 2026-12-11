import asyncio


def test_condition_notify_count_wakes_leading_waiters_only():
    from waiters import Condition

    async def run():
        condition = Condition()
        tasks = [asyncio.create_task(condition.wait()) for _ in range(3)]
        await asyncio.sleep(0)
        assert condition.notify(2) == 2
        assert await tasks[0] is True
        assert await tasks[1] is True
        assert not tasks[2].done()
        assert condition.waiter_count == 1
        assert condition.notify() == 1
        assert await tasks[2] is True

    asyncio.run(run())
