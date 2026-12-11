import datetime


def test_cron_next_run_respects_weekdays() -> None:
    from skedlite import ScheduledTask, next_run

    friday = ScheduledTask(
        "weekly",
        run_at=datetime.datetime(2024, 5, 6, 0, 0),
        cron="30 8 4",
    )

    assert next_run(friday, datetime.datetime(2024, 5, 6, 1, 0)) == datetime.datetime(
        2024, 5, 10, 8, 30
    )
    assert next_run(friday, datetime.datetime(2024, 5, 10, 8, 30)) == datetime.datetime(
        2024, 5, 17, 8, 30
    )

    weekdays = ScheduledTask(
        "weekday-morning",
        run_at=datetime.datetime(2024, 5, 6, 0, 0),
        cron="0 7 0-4",
    )
    assert next_run(weekdays, datetime.datetime(2024, 5, 10, 8, 0)) == datetime.datetime(
        2024, 5, 13, 7, 0
    )
