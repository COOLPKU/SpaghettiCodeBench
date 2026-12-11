import asyncio


def test_queue_reports_size_and_empty_state():
    from waiters import Queue

    queue = Queue()
    assert queue.empty() is True
    assert queue.qsize() == 0
    queue.put_nowait("item")
    assert queue.empty() is False
    assert queue.qsize() == 1
