import datetime

import pytest


def test_registry_lookup_reports_missing_name() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask

    registry = ScheduleRegistry()
    task = ScheduledTask("beta", run_at=datetime.datetime(2024, 5, 6, 9, 0))
    registry.add(task)

    assert registry.get("beta") is task

    with pytest.raises(KeyError) as info:
        registry.get("missing")

    assert "missing" in str(info.value)
