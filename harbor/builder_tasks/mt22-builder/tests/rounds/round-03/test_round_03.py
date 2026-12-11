import datetime

import pytest


def test_one_shot_due_window() -> None:
    from skedlite import ScheduledTask, is_due

    task = ScheduledTask("nightly", run_at=datetime.datetime(2024, 5, 6, 9, 0))

    assert is_due(task, datetime.datetime(2024, 5, 6, 8, 59)) is False
    assert is_due(task, datetime.datetime(2024, 5, 6, 9, 0)) is True
    assert is_due(task, datetime.datetime(2024, 5, 7, 0, 0)) is True

    with pytest.raises(TypeError):
        is_due(task, "2024-05-06T09:00:00")
