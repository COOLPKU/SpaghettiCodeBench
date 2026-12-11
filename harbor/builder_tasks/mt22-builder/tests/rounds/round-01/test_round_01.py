import datetime


def test_minimal_record_keeps_private_defaults() -> None:
    from skedlite import ScheduledTask

    first = ScheduledTask("nightly", run_at=datetime.datetime(2024, 5, 6, 1, 30))
    second = ScheduledTask("weekly", run_at=datetime.datetime(2024, 5, 7, 2, 0))

    assert first.task_name == "nightly"
    assert first.run_at == datetime.datetime(2024, 5, 6, 1, 30)
    assert first.labels == {}
    assert first.args == ()
    assert first.kwargs == {}

    first.labels["team"] = "ops"
    first.kwargs["attempt"] = 1
    assert second.labels == {}
    assert second.kwargs == {}
