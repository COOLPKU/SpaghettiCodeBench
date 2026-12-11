import datetime

import pytest


def test_next_run_requires_datetime_probe() -> None:
    from skedlite import ScheduledTask, next_run

    one_shot = ScheduledTask("once", run_at=datetime.datetime(2024, 5, 6, 9, 0))
    ticking = ScheduledTask(
        "tick",
        run_at=datetime.datetime(2024, 5, 6, 9, 0),
        interval_seconds=60,
    )

    for task in (one_shot, ticking):
        for bad in ("2024-05-06T08:00:00", 0, None):
            with pytest.raises(TypeError, match="after must be a datetime"):
                next_run(task, bad)
