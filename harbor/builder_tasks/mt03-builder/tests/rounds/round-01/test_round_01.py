import asyncio


def test_condition_reports_no_waiters():
    from waiters import Condition

    assert Condition().waiter_count == 0
