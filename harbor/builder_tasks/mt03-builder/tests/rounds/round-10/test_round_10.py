import asyncio


def test_condition_cancel_waiters_cancels_blocked_tasks():
    from waiters import Condition

    async def run():
        condition = Condition()
        tasks = [asyncio.create_task(condition.wait()) for _ in range(2)]
        await asyncio.sleep(0)
        condition.cancel_waiters()
        for task in tasks:
            try:
                await task
            except asyncio.CancelledError:
                pass
        assert condition.waiter_count == 0

    asyncio.run(run())
