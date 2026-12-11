import asyncio


def test_event_cancel_waiters_cancels_all_pending_tasks():
    from waiters import Event

    async def run():
        event = Event()
        tasks = [asyncio.create_task(event.wait()) for _ in range(2)]
        await asyncio.sleep(0)
        assert event.cancel_waiters() == 2
        for task in tasks:
            try:
                await task
            except asyncio.CancelledError:
                pass
        assert event.waiter_count == 0
        assert event.is_set() is False

    asyncio.run(run())
