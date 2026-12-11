import asyncio


def test_event_set_is_visible_to_later_waiters():
    from waiters import Event

    async def run():
        event = Event()
        event.set()
        assert event.is_set() is True
        assert await event.wait() is True

    asyncio.run(run())
