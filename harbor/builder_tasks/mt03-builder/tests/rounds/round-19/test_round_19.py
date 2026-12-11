import asyncio


def test_event_clear_resets_state():
    from waiters import Event

    event = Event()
    event.set()
    event.clear()
    assert event.is_set() is False
