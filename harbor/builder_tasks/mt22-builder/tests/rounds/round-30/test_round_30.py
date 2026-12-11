import datetime

import pytest


def test_registry_upcoming_merges_tasks() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask

    registry = ScheduleRegistry()
    registry.add(ScheduledTask("b", run_at=datetime.datetime(2024, 5, 6, 9, 0)))
    registry.add(
        ScheduledTask(
            "a",
            run_at=datetime.datetime(2024, 5, 6, 9, 0),
            interval_seconds=1800,
        )
    )

    assert registry.upcoming(datetime.datetime(2024, 5, 6, 8, 0), 3) == [
        (datetime.datetime(2024, 5, 6, 9, 0), "a"),
        (datetime.datetime(2024, 5, 6, 9, 0), "b"),
        (datetime.datetime(2024, 5, 6, 9, 30), "a"),
    ]

    with pytest.raises(ValueError):
        registry.upcoming(datetime.datetime(2024, 5, 6, 8, 0), 0)
