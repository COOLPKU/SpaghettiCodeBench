import datetime


def test_cron_due_requires_matching_whole_minute() -> None:
    from skedlite import ScheduledTask, is_due

    task = ScheduledTask(
        "cron-job",
        run_at=datetime.datetime(2024, 5, 6, 9, 0),
        cron="0 9 *",
    )

    assert is_due(task, datetime.datetime(2024, 5, 6, 9, 0)) is True
    assert is_due(task, datetime.datetime(2024, 5, 6, 9, 1)) is False
    assert is_due(task, datetime.datetime(2024, 5, 6, 9, 0, 30)) is False
    assert is_due(task, datetime.datetime(2024, 5, 6, 8, 0)) is False
