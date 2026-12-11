import datetime


def test_remove_if_returns_removed_tasks() -> None:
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

    removed = registry.remove_if(lambda task: task.labels.get("team") == "ops")

    assert [task.task_name for task in removed] == ["a", "c"]
    assert registry.names == ["b"]
    assert registry.remove_if(lambda task: False) == []
