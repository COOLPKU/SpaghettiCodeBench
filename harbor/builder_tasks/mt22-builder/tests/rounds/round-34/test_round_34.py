import datetime


def test_kind_reports_trigger_field() -> None:
    from skedlite import ScheduledTask

    run_at = datetime.datetime(2024, 5, 6, 9, 0)
    assert ScheduledTask("a", run_at=run_at).kind == "one-shot"
    assert (
        ScheduledTask("b", run_at=run_at, interval_seconds=60).kind == "interval"
    )
    assert ScheduledTask("c", run_at=run_at, cron="0 9 *").kind == "cron"
