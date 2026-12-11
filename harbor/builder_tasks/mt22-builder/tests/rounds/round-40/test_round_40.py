import datetime


def test_cron_weekday_names_drive_next_run() -> None:
    from skedlite import ScheduledTask, cron_fields, next_run

    task = ScheduledTask(
        "weekday-morning",
        run_at=datetime.datetime(2024, 5, 6, 0, 0),
        cron="0 9 mon-fri",
    )

    minutes, hours, weekdays = cron_fields(task)
    assert minutes == frozenset({0})
    assert hours == frozenset({9})
    assert weekdays == frozenset({0, 1, 2, 3, 4})

    friday = datetime.datetime(2024, 5, 10, 9, 0)
    assert next_run(task, friday) == datetime.datetime(2024, 5, 13, 9, 0)
