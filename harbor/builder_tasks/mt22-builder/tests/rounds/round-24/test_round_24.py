import datetime


def test_cron_fields_parse_three_fields() -> None:
    from skedlite import ScheduledTask, cron_fields

    task = ScheduledTask(
        "cron-job",
        run_at=datetime.datetime(2024, 5, 6, 9, 0),
        cron="0,30 9-10 *",
    )
    minutes, hours, weekdays = cron_fields(task)

    assert minutes == frozenset({0, 30})
    assert hours == frozenset({9, 10})
    assert weekdays == frozenset(range(7))

    one_shot = ScheduledTask("once", run_at=datetime.datetime(2024, 5, 6, 9, 0))
    assert cron_fields(one_shot) is None
