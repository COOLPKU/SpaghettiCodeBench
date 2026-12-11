import datetime


def test_registry_select_preserves_registration_order() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask

    registry = ScheduleRegistry()
    registry.add(ScheduledTask("beta", run_at=datetime.datetime(2024, 5, 6, 9, 0)))
    registry.add(ScheduledTask("alpha", run_at=datetime.datetime(2024, 5, 6, 9, 30)))
    registry.add(ScheduledTask("gamma", run_at=datetime.datetime(2024, 5, 6, 10, 0)))

    selected = registry.select(lambda task: task.task_name != "alpha")

    assert [task.task_name for task in selected] == ["beta", "gamma"]
    assert len(registry) == 3
