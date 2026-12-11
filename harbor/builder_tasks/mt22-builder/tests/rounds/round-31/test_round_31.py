import datetime

import pytest


def test_report_renders_next_instants() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask, schedule_report

    registry = ScheduleRegistry()
    registry.add(
        ScheduledTask(
            "a",
            run_at=datetime.datetime(2024, 5, 6, 9, 0),
            interval_seconds=1800,
        )
    )
    registry.add(ScheduledTask("once", run_at=datetime.datetime(2024, 5, 6, 9, 0)))
    registry.add(ScheduledTask("done", run_at=datetime.datetime(2024, 5, 6, 7, 0)))

    report = schedule_report(registry, datetime.datetime(2024, 5, 6, 8, 0))

    assert report["next"] == {
        "a": "2024-05-06T09:00:00",
        "once": "2024-05-06T09:00:00",
        "done": None,
    }
    assert schedule_report(registry)["next"] == {}

    with pytest.raises(TypeError):
        schedule_report(registry, "2024-05-06T08:00:00")
