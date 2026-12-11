import datetime

import pytest


def test_record_validates_and_copies_inputs() -> None:
    from skedlite import ScheduledTask

    labels = {"team": "ops"}
    kwargs = {"attempt": 1}
    task = ScheduledTask(
        "nightly",
        run_at=datetime.datetime(2024, 5, 6, 1, 30),
        labels=labels,
        args=[1, 2],
        kwargs=kwargs,
    )

    assert task.labels == {"team": "ops"}
    assert task.args == (1, 2)
    assert task.kwargs == {"attempt": 1}

    labels["team"] = "changed"
    kwargs["attempt"] = 2
    assert task.labels == {"team": "ops"}
    assert task.kwargs == {"attempt": 1}

    with pytest.raises(ValueError):
        ScheduledTask("   ", run_at=datetime.datetime(2024, 5, 6))

    with pytest.raises(TypeError):
        ScheduledTask("nightly", run_at="2024-05-06")

    with pytest.raises(TypeError):
        ScheduledTask("nightly", run_at=datetime.datetime(2024, 5, 6), labels=[])
