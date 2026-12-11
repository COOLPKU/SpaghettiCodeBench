import asyncio

import pytest


def test_queue_peek_preserves_the_front_item():
    from waiters import Queue

    queue = Queue()
    queue.put_nowait("first")
    queue.put_nowait("second")
    assert queue.peek() == "first"
    assert queue.get_nowait() == "first"
    assert queue.qsize() == 1
    with pytest.raises(asyncio.QueueEmpty):
        Queue().peek()
