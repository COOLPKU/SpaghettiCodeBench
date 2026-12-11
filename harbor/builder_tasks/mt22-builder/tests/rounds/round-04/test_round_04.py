import datetime


def test_one_shot_next_run_is_strict() -> None:
    from skedlite import ScheduledTask, next_run

    task = ScheduledTask("nightly", run_at=datetime.datetime(2024, 5, 6, 9, 0))

    assert next_run(task, datetime.datetime(2024, 5, 6, 8, 59)) == datetime.datetime(
        2024, 5, 6, 9, 0
    )
    assert next_run(task, datetime.datetime(2024, 5, 6, 9, 0)) is None
    assert next_run(task, datetime.datetime(2024, 5, 6, 9, 1)) is None
