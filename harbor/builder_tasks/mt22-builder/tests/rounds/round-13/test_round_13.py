import datetime


def test_report_counts_registered_tasks() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask, schedule_report

    registry = ScheduleRegistry()
    for name in ("a", "b", "c"):
        registry.add(ScheduledTask(name, run_at=datetime.datetime(2024, 5, 6, 9, 0)))

    report = schedule_report(registry)

    assert report["count"] == 3
    assert report["one_shot"] == 3
    assert report["repeating"] == 0
