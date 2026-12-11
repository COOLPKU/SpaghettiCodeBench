import datetime

import pytest


def test_registry_remove_returns_task_and_preserves_order() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask

    registry = ScheduleRegistry()
    first = ScheduledTask("beta", run_at=datetime.datetime(2024, 5, 6, 9, 0))
    second = ScheduledTask("alpha", run_at=datetime.datetime(2024, 5, 6, 9, 30))
    registry.add(first)
    registry.add(second)

    removed = registry.remove("beta")

    assert removed is first
    assert len(registry) == 1
    assert [task.task_name for task in registry.tasks] == ["alpha"]

    with pytest.raises(KeyError):
        registry.remove("beta")
