import datetime


def test_report_integrates_kinds_labels_and_overdue() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask, schedule_report

    registry = ScheduleRegistry()
    registry.add(
        ScheduledTask(
            "past", run_at=datetime.datetime(2024, 5, 6, 7, 0), labels={"team": "ops"}
        )
    )
    registry.add(
        ScheduledTask(
            "once",
            run_at=datetime.datetime(2024, 5, 6, 9, 0),
            labels={"team": "ops", "env": "prod"},
        )
    )
    registry.add(
        ScheduledTask(
            "tick",
            run_at=datetime.datetime(2024, 5, 6, 7, 0),
            interval_seconds=600,
            labels={"env": "prod"},
        )
    )
    registry.add(
        ScheduledTask(
            "cron",
            run_at=datetime.datetime(2024, 5, 6, 6, 0),
            cron="* * *",
        )
    )

    report = schedule_report(registry, datetime.datetime(2024, 5, 6, 8, 0))

    assert report["count"] == 4
    assert report["one_shot"] == 2
    assert report["interval"] == 1
    assert report["cron"] == 1
    assert report["repeating"] == 2
    assert report["labels"] == ["env", "team"]
    assert report["overdue"] == 1
    assert report["next"] == {
        "past": None,
        "once": "2024-05-06T09:00:00",
        "tick": "2024-05-06T08:10:00",
        "cron": "2024-05-06T08:01:00",
    }
