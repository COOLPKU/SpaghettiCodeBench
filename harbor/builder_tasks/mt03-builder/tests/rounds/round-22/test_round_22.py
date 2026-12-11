import asyncio


def test_event_waiter_count_tracks_pending_only():
    from waiters import Event

    async def run():
        event = Event()
        assert event.waiter_count == 0
        task = asyncio.create_task(event.wait())
        await asyncio.sleep(0)
        assert event.waiter_count == 1
        event.set()
        assert await task is True
        assert event.waiter_count == 0

    asyncio.run(run())
