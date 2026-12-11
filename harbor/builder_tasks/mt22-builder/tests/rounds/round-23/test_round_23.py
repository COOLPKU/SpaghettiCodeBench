import datetime


def test_interval_due_instants() -> None:
    from skedlite import ScheduledTask, is_due

    task = ScheduledTask(
        "tick",
        run_at=datetime.datetime(2024, 5, 6, 9, 0),
        interval_seconds=900,
    )

    assert is_due(task, datetime.datetime(2024, 5, 6, 8, 0)) is False
    assert is_due(task, datetime.datetime(2024, 5, 6, 9, 0)) is True
    assert is_due(task, datetime.datetime(2024, 5, 6, 9, 15)) is True
    assert is_due(task, datetime.datetime(2024, 5, 6, 9, 5)) is False
