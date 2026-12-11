import datetime

import pytest


def test_due_between_enumerates_window() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask, due_between

    registry = ScheduleRegistry()
    registry.add(
        ScheduledTask(
            "tick",
            run_at=datetime.datetime(2024, 5, 6, 9, 0),
            interval_seconds=1800,
        )
    )
    registry.add(ScheduledTask("once", run_at=datetime.datetime(2024, 5, 6, 10, 15)))

    start = datetime.datetime(2024, 5, 6, 9, 0)
    end = datetime.datetime(2024, 5, 6, 10, 0)
    assert due_between(registry, start, end) == [
        (datetime.datetime(2024, 5, 6, 9, 0), "tick"),
        (datetime.datetime(2024, 5, 6, 9, 30), "tick"),
        (datetime.datetime(2024, 5, 6, 10, 0), "tick"),
    ]

    assert due_between(registry, end, datetime.datetime(2024, 5, 6, 11, 0)) == [
        (datetime.datetime(2024, 5, 6, 10, 0), "tick"),
        (datetime.datetime(2024, 5, 6, 10, 15), "once"),
        (datetime.datetime(2024, 5, 6, 10, 30), "tick"),
        (datetime.datetime(2024, 5, 6, 11, 0), "tick"),
    ]

    with pytest.raises(ValueError):
        due_between(registry, end, start)
    with pytest.raises(TypeError):
        due_between(registry, "start", end)
