import asyncio

import pytest


def test_queue_put_nowait_rejects_item_when_full():
    from waiters import Queue

    queue = Queue(1)
    queue.put_nowait(1)
    with pytest.raises(asyncio.QueueFull):
        queue.put_nowait(2)
    assert queue.qsize() == 1
