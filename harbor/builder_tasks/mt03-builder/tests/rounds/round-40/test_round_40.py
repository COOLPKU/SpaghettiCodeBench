import asyncio


def test_queue_clear_removes_and_counts_stored_items():
    from waiters import Queue

    queue = Queue(3)
    queue.put_nowait("one")
    queue.put_nowait("two")
    assert queue.clear() == 2
    assert queue.empty() is True
    assert queue.qsize() == 0
    assert queue.clear() == 0
