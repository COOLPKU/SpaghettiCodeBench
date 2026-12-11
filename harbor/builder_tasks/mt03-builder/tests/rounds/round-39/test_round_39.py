import asyncio

import pytest


def test_queue_rejects_negative_capacity():
    from waiters import Queue

    with pytest.raises(ValueError):
        Queue(-1)
