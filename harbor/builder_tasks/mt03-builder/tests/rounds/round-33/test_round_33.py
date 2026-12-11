import asyncio


def test_queue_returns_items_in_fifo_order():
    from waiters import Queue

    queue = Queue()
    queue.put_nowait(1)
    queue.put_nowait(2)
    assert queue.get_nowait() == 1
    assert queue.get_nowait() == 2
