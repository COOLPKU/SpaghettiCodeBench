import datetime

import pytest


def test_upcoming_lists_next_runs() -> None:
    from skedlite import ScheduledTask, upcoming

    task = ScheduledTask(
        "cron-job",
        run_at=datetime.datetime(2024, 5, 6, 0, 0),
        cron="0 */6 *",
    )

    assert upcoming(task, datetime.datetime(2024, 5, 6, 7, 0), 3) == [
        datetime.datetime(2024, 5, 6, 12, 0),
        datetime.datetime(2024, 5, 6, 18, 0),
        datetime.datetime(2024, 5, 7, 0, 0),
    ]

    one_shot = ScheduledTask("once", run_at=datetime.datetime(2024, 5, 6, 9, 0))
    assert upcoming(one_shot, datetime.datetime(2024, 5, 6, 10, 0), 3) == []

    for bad in (0, -1, True, 2.5):
        with pytest.raises(ValueError):
            upcoming(task, datetime.datetime(2024, 5, 6, 7, 0), bad)
