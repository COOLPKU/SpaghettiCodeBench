import datetime


def test_registry_find_by_label() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask

    registry = ScheduleRegistry()
    registry.add(
        ScheduledTask(
            "a", run_at=datetime.datetime(2024, 5, 6, 9, 0), labels={"team": "ops"}
        )
    )
    registry.add(
        ScheduledTask(
            "b", run_at=datetime.datetime(2024, 5, 6, 9, 30), labels={"team": "dev"}
        )
    )
    registry.add(
        ScheduledTask(
            "c", run_at=datetime.datetime(2024, 5, 6, 10, 0), labels={"team": "ops"}
        )
    )

    assert [task.task_name for task in registry.find("team", "ops")] == ["a", "c"]
    assert registry.find("team", "nope") == []
    assert registry.find("missing", "ops") == []
