import asyncio


def test_condition_cancel_waiters_reports_and_cancels_pending():
    from waiters import Condition

    async def run():
        condition = Condition()
        tasks = [asyncio.create_task(condition.wait()) for _ in range(2)]
        await asyncio.sleep(0)
        assert condition.cancel_waiters() == 2
        assert condition.cancel_waiters() == 0
        results = await asyncio.gather(*tasks, return_exceptions=True)
        assert all(isinstance(result, asyncio.CancelledError) for result in results)
        assert condition.waiter_count == 0

    asyncio.run(run())
