import datetime


def test_with_payload_copies_values() -> None:
    from skedlite import ScheduledTask

    task = ScheduledTask(
        "nightly",
        run_at=datetime.datetime(2024, 5, 6, 9, 0),
        labels={"team": "ops"},
        args=(1,),
        kwargs={"x": 1},
    )
    args = [2, 3]
    kwargs = {"y": 2}

    updated = task.with_payload(args, kwargs)

    assert updated.args == (2, 3)
    assert updated.kwargs == {"y": 2}
    assert updated.labels == {"team": "ops"}
    assert updated.kind == task.kind
    assert task.args == (1,)
    assert task.kwargs == {"x": 1}
    assert updated.labels is not task.labels

    kwargs["y"] = 99
    assert updated.kwargs == {"y": 2}
