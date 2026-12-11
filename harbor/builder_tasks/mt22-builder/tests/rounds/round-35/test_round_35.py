import datetime

import pytest


def test_report_lines_are_sorted_and_rendered() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask, report_lines

    registry = ScheduleRegistry()
    registry.add(ScheduledTask("b", run_at=datetime.datetime(2024, 5, 6, 8, 30)))
    registry.add(
        ScheduledTask(
            "a", run_at=datetime.datetime(2024, 5, 6, 9, 0), interval_seconds=1800
        )
    )

    lines = report_lines(registry, datetime.datetime(2024, 5, 6, 8, 0))

    assert lines == [
        "a kind=interval next=2024-05-06T09:00:00",
        "b kind=one-shot next=2024-05-06T08:30:00",
    ]

    with pytest.raises(TypeError):
        report_lines(registry, "2024-05-06T08:00:00")
