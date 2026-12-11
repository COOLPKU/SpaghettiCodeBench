import asyncio

import pytest


def test_queue_get_nowait_rejects_empty_queue():
    from waiters import Queue

    with pytest.raises(asyncio.QueueEmpty):
        Queue().get_nowait()
