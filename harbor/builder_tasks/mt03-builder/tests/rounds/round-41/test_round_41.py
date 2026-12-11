import asyncio


def test_queue_drain_returns_items_in_fifo_order_and_empties_queue():
    from waiters import Queue

    queue = Queue(3)
    queue.put_nowait("one")
    queue.put_nowait("two")
    assert queue.drain() == ["one", "two"]
    assert queue.empty() is True
    assert queue.qsize() == 0
    assert queue.drain() == []
