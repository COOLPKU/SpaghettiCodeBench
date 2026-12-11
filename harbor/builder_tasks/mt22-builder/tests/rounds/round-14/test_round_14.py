import datetime

import pytest


def test_interval_must_be_positive_integer() -> None:
    from skedlite import ScheduledTask

    task = ScheduledTask(
        "tick",
        run_at=datetime.datetime(2024, 5, 6, 9, 0),
        interval_seconds=300,
    )
    assert task.interval_seconds == 300

    for bad in (0, -5):
        with pytest.raises(ValueError):
            ScheduledTask(
                "tick", run_at=datetime.datetime(2024, 5, 6, 9, 0), interval_seconds=bad
            )

    for bad in (True, 2.5, "300"):
        with pytest.raises(TypeError):
            ScheduledTask(
                "tick", run_at=datetime.datetime(2024, 5, 6, 9, 0), interval_seconds=bad
            )
