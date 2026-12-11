import asyncio


def test_event_set_wakes_every_pending_waiter():
    from waiters import Event

    async def run():
        event = Event()
        tasks = [asyncio.create_task(event.wait()) for _ in range(2)]
        await asyncio.sleep(0)
        event.set()
        assert await asyncio.gather(*tasks) == [True, True]
        assert await event.wait() is True

    asyncio.run(run())
