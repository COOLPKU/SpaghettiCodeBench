import datetime


def test_with_labels_returns_updated_copy() -> None:
    from skedlite import ScheduledTask

    task = ScheduledTask(
        "nightly",
        run_at=datetime.datetime(2024, 5, 6, 9, 0),
        labels={"team": "ops"},
    )

    tagged = task.with_labels(env="prod")

    assert tagged.labels == {"team": "ops", "env": "prod"}
    assert task.labels == {"team": "ops"}
    assert tagged.task_name == task.task_name
    assert tagged.run_at == task.run_at
    assert tagged.with_labels(env="dev").labels["env"] == "dev"
