import datetime


def test_cron_next_run_respects_anchor() -> None:
    from skedlite import ScheduledTask, next_run

    task = ScheduledTask(
        "cron-job",
        run_at=datetime.datetime(2024, 5, 8, 12, 0),
        cron="0 9 *",
    )

    assert next_run(task, datetime.datetime(2024, 5, 6, 10, 0)) == datetime.datetime(
        2024, 5, 9, 9, 0
    )
    assert next_run(task, datetime.datetime(2024, 5, 8, 12, 0)) == datetime.datetime(
        2024, 5, 9, 9, 0
    )
