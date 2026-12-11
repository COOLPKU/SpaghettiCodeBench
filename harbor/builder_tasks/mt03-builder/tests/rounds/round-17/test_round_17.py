import asyncio


def test_event_starts_clear():
    from waiters import Event

    assert Event().is_set() is False
