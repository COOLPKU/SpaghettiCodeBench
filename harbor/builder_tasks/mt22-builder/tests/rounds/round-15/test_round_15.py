import datetime


def test_interval_next_run_uses_anchor_grid() -> None:
    from skedlite import ScheduledTask, next_run

    task = ScheduledTask(
        "tick",
        run_at=datetime.datetime(2024, 5, 6, 9, 0),
        interval_seconds=600,
    )

    assert next_run(task, datetime.datetime(2024, 5, 6, 8, 59)) == datetime.datetime(
        2024, 5, 6, 9, 0
    )
    assert next_run(task, datetime.datetime(2024, 5, 6, 9, 0)) == datetime.datetime(
        2024, 5, 6, 9, 10
    )
    assert next_run(task, datetime.datetime(2024, 5, 6, 9, 7)) == datetime.datetime(
        2024, 5, 6, 9, 10
    )
