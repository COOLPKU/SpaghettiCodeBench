import asyncio


def test_queue_reports_full_at_capacity():
    from waiters import Queue

    queue = Queue(1)
    assert queue.full() is False
    queue.put_nowait(1)
    assert queue.full() is True
