import datetime


def test_registry_due_orders_by_anchor_then_name() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask

    registry = ScheduleRegistry()
    registry.add(ScheduledTask("b", run_at=datetime.datetime(2024, 5, 6, 8, 0)))
    registry.add(ScheduledTask("c", run_at=datetime.datetime(2024, 5, 6, 10, 0)))
    registry.add(ScheduledTask("a", run_at=datetime.datetime(2024, 5, 6, 8, 0)))

    due = registry.due(datetime.datetime(2024, 5, 6, 9, 0))

    assert [task.task_name for task in due] == ["a", "b"]
