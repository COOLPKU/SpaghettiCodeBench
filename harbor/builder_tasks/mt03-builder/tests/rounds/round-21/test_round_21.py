import asyncio


def test_event_zero_timeout_returns_false_when_clear():
    from waiters import Event

    async def run():
        event = Event()
        assert await event.wait(0) is False

    asyncio.run(run())
