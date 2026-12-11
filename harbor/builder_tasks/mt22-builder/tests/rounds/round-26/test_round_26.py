import datetime


def test_cron_next_run_matches_minutes_and_hours() -> None:
    from skedlite import ScheduledTask, next_run

    task = ScheduledTask(
        "cron-job",
        run_at=datetime.datetime(2024, 5, 6, 0, 0),
        cron="15 9 *",
    )

    assert next_run(task, datetime.datetime(2024, 5, 6, 8, 0)) == datetime.datetime(
        2024, 5, 6, 9, 15
    )
    assert next_run(task, datetime.datetime(2024, 5, 6, 9, 15)) == datetime.datetime(
        2024, 5, 7, 9, 15
    )
    assert next_run(task, datetime.datetime(2024, 5, 6, 23, 59)) == datetime.datetime(
        2024, 5, 7, 9, 15
    )

    restricted = ScheduledTask(
        "restricted",
        run_at=datetime.datetime(2024, 5, 6, 0, 0),
        cron="0 9 *",
    )
    assert next_run(restricted, datetime.datetime(2024, 5, 6, 8, 0)) == datetime.datetime(
        2024, 5, 6, 9, 0
    )
