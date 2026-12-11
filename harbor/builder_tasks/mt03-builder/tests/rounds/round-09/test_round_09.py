import asyncio

import pytest


def test_condition_notify_rejects_invalid_counts():
    from waiters import Condition

    condition = Condition()
    with pytest.raises(ValueError):
        condition.notify(True)
    with pytest.raises(ValueError):
        condition.notify(-1)
    assert condition.waiter_count == 0
