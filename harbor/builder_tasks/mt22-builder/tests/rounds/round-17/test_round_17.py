import datetime

import pytest


def test_cron_requires_three_fields_and_excludes_interval() -> None:
    from skedlite import ScheduledTask

    task = ScheduledTask(
        "cron-job",
        run_at=datetime.datetime(2024, 5, 6, 0, 0),
        cron="*/15 9-17 *",
    )
    assert task.cron == "*/15 9-17 *"

    for bad in ("* *", "* * * *", ""):
        with pytest.raises(ValueError):
            ScheduledTask(
                "cron-job", run_at=datetime.datetime(2024, 5, 6), cron=bad
            )

    with pytest.raises(ValueError):
        ScheduledTask(
            "cron-job",
            run_at=datetime.datetime(2024, 5, 6),
            cron="* * *",
            interval_seconds=60,
        )

    with pytest.raises(TypeError):
        ScheduledTask("cron-job", run_at=datetime.datetime(2024, 5, 6), cron=15)
