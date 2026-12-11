import datetime

import pytest


def test_registry_keeps_registration_order() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask

    registry = ScheduleRegistry()
    first = ScheduledTask("beta", run_at=datetime.datetime(2024, 5, 6, 9, 0))
    second = ScheduledTask("alpha", run_at=datetime.datetime(2024, 5, 6, 9, 30))

    assert registry.add(first) is first
    registry.add(second)
    assert len(registry) == 2
    assert [task.task_name for task in registry.tasks] == ["beta", "alpha"]

    with pytest.raises(TypeError):
        registry.add("beta")
    with pytest.raises(ValueError):
        registry.add(ScheduledTask("beta", run_at=datetime.datetime(2024, 5, 6)))
