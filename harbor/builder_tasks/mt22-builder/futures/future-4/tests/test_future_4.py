"""Future 4: tasks and registries round-trip through plain dicts/lists."""

import datetime as dt
import json

import pytest

D = dt.datetime


def task(name, run_at, **extra):
    from skedlite import ScheduledTask

    return ScheduledTask(task_name=name, run_at=run_at, **extra)


def sample_tasks():
    return [
        task("nightly", D(2024, 5, 6, 1, 30), cron="0 9 mon-fri", labels={"team": "ops", "env": "prod"},
             args=(1, "x"), kwargs={"retries": 3, "queue": "fast"}),
        task("tick", D(2024, 5, 6, 9, 0), interval_seconds=600, labels={"team": "infra"}),
        task("once", D(2024, 5, 6, 9, 5)),
        task("odd", D(2024, 5, 6, 9, 0, 30, 250000), cron="*/20 9-10 *"),
    ]


def registry_of(tasks):
    from skedlite import ScheduleRegistry

    registry = ScheduleRegistry()
    for item in tasks:
        registry.add(item)
    return registry


DICT_KEYS = {"task_name", "run_at", "interval_seconds", "cron", "labels", "args", "kwargs"}


def test_to_dict_has_exactly_the_published_shape():
    nightly, tick, once, odd = sample_tasks()
    assert nightly.to_dict() == {
        "task_name": "nightly",
        "run_at": "2024-05-06T01:30:00",
        "interval_seconds": None,
        "cron": "0 9 mon-fri",
        "labels": {"team": "ops", "env": "prod"},
        "args": [1, "x"],
        "kwargs": {"retries": 3, "queue": "fast"},
    }
    assert tick.to_dict() == {
        "task_name": "tick",
        "run_at": "2024-05-06T09:00:00",
        "interval_seconds": 600,
        "cron": None,
        "labels": {"team": "infra"},
        "args": [],
        "kwargs": {},
    }
    assert once.to_dict() == {
        "task_name": "once",
        "run_at": "2024-05-06T09:05:00",
        "interval_seconds": None,
        "cron": None,
        "labels": {},
        "args": [],
        "kwargs": {},
    }
    assert odd.to_dict()["run_at"] == "2024-05-06T09:00:30.250000"
    for item in (nightly, tick, once, odd):
        assert set(item.to_dict()) == DICT_KEYS


def test_to_dict_is_json_compatible_and_returns_fresh_containers():
    item = sample_tasks()[0]
    first = item.to_dict()
    assert json.loads(json.dumps(first)) == first
    first["labels"]["team"] = "changed"
    first["args"].append("extra")
    first["kwargs"]["retries"] = 99
    second = item.to_dict()
    assert second is not first and second["labels"] is not first["labels"]
    assert second["labels"] == {"team": "ops", "env": "prod"}
    assert second["args"] == [1, "x"] and second["kwargs"] == {"retries": 3, "queue": "fast"}
    assert item.labels == {"team": "ops", "env": "prod"}
    assert item.args == (1, "x")


def test_from_dict_rebuilds_every_field_and_the_trigger_kind():
    from skedlite import ScheduledTask

    for item in sample_tasks():
        rebuilt = ScheduledTask.from_dict(item.to_dict())
        assert rebuilt is not item
        assert rebuilt.task_name == item.task_name
        assert rebuilt.run_at == item.run_at
        assert rebuilt.interval_seconds == item.interval_seconds
        assert rebuilt.cron == item.cron
        assert rebuilt.labels == item.labels
        assert rebuilt.args == item.args and isinstance(rebuilt.args, tuple)
        assert rebuilt.kwargs == item.kwargs
        assert rebuilt.kind == item.kind
        assert rebuilt.to_dict() == item.to_dict()
        # JSON text in between does not change anything either
        via_json = ScheduledTask.from_dict(json.loads(json.dumps(item.to_dict())))
        assert via_json.to_dict() == item.to_dict()


def test_from_dict_optional_keys_default_like_the_constructor():
    from skedlite import ScheduledTask

    minimal = ScheduledTask.from_dict({"task_name": "m", "run_at": "2024-05-06T09:00:00"})
    assert minimal.kind == "one-shot"
    assert minimal.labels == {} and minimal.args == () and minimal.kwargs == {}
    assert minimal.interval_seconds is None and minimal.cron is None
    second = ScheduledTask.from_dict({"task_name": "m", "run_at": "2024-05-06T09:00:00"})
    assert second.labels is not minimal.labels and second.kwargs is not minimal.kwargs


def test_from_dict_copies_the_input_containers():
    from skedlite import ScheduledTask

    data = sample_tasks()[0].to_dict()
    rebuilt = ScheduledTask.from_dict(data)
    data["labels"]["team"] = "changed"
    data["args"].append("extra")
    data["kwargs"]["retries"] = 99
    assert rebuilt.labels["team"] == "ops"
    assert rebuilt.args == (1, "x") and rebuilt.kwargs["retries"] == 3
    assert data["run_at"] == "2024-05-06T01:30:00"  # the input dict is otherwise untouched


GOOD = {"task_name": "ok", "run_at": "2024-05-06T09:00:00"}


def broken(**changes):
    data = dict(GOOD)
    data.update(changes)
    return data


TYPE_ERRORS = [
    None,
    [],
    "task_name",
    ("task_name", "run_at"),
    broken(run_at=D(2024, 5, 6, 9, 0)),
    broken(run_at=20240506),
    broken(labels=["a"]),
    broken(kwargs=["a"]),
    broken(args="ab"),
    broken(interval_seconds=True),
    broken(interval_seconds="5"),
    broken(cron=15),
]
VALUE_ERRORS = [
    {"run_at": "2024-05-06T09:00:00"},
    {"task_name": "ok"},
    broken(extra=1),
    broken(run_at="yesterday"),
    broken(task_name="  "),
    broken(interval_seconds=0),
    broken(interval_seconds=-5),
    broken(cron="* *"),
    broken(cron="* * *", interval_seconds=60),
]


@pytest.mark.parametrize("data", TYPE_ERRORS, ids=repr)
def test_from_dict_type_errors(data):
    from skedlite import ScheduledTask

    with pytest.raises(TypeError):
        ScheduledTask.from_dict(data)


@pytest.mark.parametrize("data", VALUE_ERRORS, ids=repr)
def test_from_dict_value_errors(data):
    from skedlite import ScheduledTask

    with pytest.raises(ValueError):
        ScheduledTask.from_dict(data)


def test_registry_to_list_follows_registration_order_and_is_fresh():
    from skedlite import ScheduleRegistry

    assert ScheduleRegistry().to_list() == []
    registry = registry_of(sample_tasks())
    dumped = registry.to_list()
    assert [row["task_name"] for row in dumped] == ["nightly", "tick", "once", "odd"]
    assert dumped == [item.to_dict() for item in registry.tasks]
    dumped.pop()
    dumped[0]["labels"].clear()
    assert len(registry) == 4 and registry.get("nightly").labels["team"] == "ops"
    assert len(registry.to_list()) == 4


def test_registry_from_list_builds_a_fresh_ordered_registry():
    from skedlite import ScheduleRegistry

    original = registry_of(sample_tasks())
    clone = ScheduleRegistry.from_list(original.to_list())
    assert isinstance(clone, ScheduleRegistry) and clone is not original
    assert clone.names == original.names == ["nightly", "tick", "once", "odd"]
    assert clone.get("tick") is not original.get("tick")
    assert clone.to_list() == original.to_list()
    assert ScheduleRegistry.from_list(tuple(original.to_list())).names == original.names
    assert ScheduleRegistry.from_list([]).names == []
    clone.remove("once")
    assert "once" in original and len(original) == 4


def test_registry_from_list_errors():
    from skedlite import ScheduleRegistry

    row = {"task_name": "a", "run_at": "2024-05-06T09:00:00"}
    for bad in (None, {"a": row}, "[]", 5):
        with pytest.raises(TypeError):
            ScheduleRegistry.from_list(bad)
    with pytest.raises(TypeError):
        ScheduleRegistry.from_list([row, None])
    with pytest.raises(ValueError):
        ScheduleRegistry.from_list([row, dict(row)])  # duplicate name
    with pytest.raises(ValueError):
        ScheduleRegistry.from_list([row, dict(row, task_name="b", cron="* *")])
    with pytest.raises(ValueError):
        ScheduleRegistry.from_list([row, dict(row, task_name="b", surprise=True)])


def observe(registry):
    """Everything a consumer can see of a registry through the published API."""
    from skedlite import (
        due_between,
        is_due,
        merge_schedules,
        next_run,
        report_lines,
        schedule_report,
        upcoming,
    )

    probes = [D(2024, 5, 6, 8, 0), D(2024, 5, 6, 9, 0), D(2024, 5, 6, 9, 5), D(2024, 5, 10, 9, 40)]
    seen = {"names": registry.names, "n": len(registry)}
    for item in registry.tasks:
        seen[item.task_name] = (
            item.kind,
            [next_run(item, probe) for probe in probes],
            [is_due(item, probe + dt.timedelta(minutes=20)) for probe in probes],
            upcoming(item, probes[0], 5),
            item.with_labels(extra="1").to_dict(),
        )
    seen["due"] = [item.task_name for item in registry.due(D(2024, 5, 6, 9, 20))]
    seen["upcoming"] = registry.upcoming(probes[0], 8)
    seen["between"] = due_between(registry, D(2024, 5, 6, 9, 0), D(2024, 5, 6, 10, 0))
    seen["report"] = schedule_report(registry, D(2024, 5, 6, 9, 30))
    seen["lines"] = report_lines(registry, D(2024, 5, 6, 9, 30))
    seen["merged"] = merge_schedules(registry, registry).to_list()
    return seen


def test_rebuilt_registry_behaves_exactly_like_the_original():
    from skedlite import ScheduleRegistry

    original = registry_of(sample_tasks())
    expected = observe(original)
    # the comparison is not vacuous
    assert expected["report"]["next"]["tick"] == "2024-05-06T09:40:00"
    assert expected["lines"][0].startswith("nightly kind=cron next=2024-05-07T09:00:00")
    assert expected["between"][:2] == [(D(2024, 5, 6, 9, 0), "nightly"), (D(2024, 5, 6, 9, 0), "tick")]
    assert expected["tick"][4]["labels"] == {"team": "infra", "extra": "1"}

    assert observe(ScheduleRegistry.from_list(original.to_list())) == expected
    reloaded = ScheduleRegistry.from_list(json.loads(json.dumps(original.to_list())))
    assert observe(reloaded) == expected
    # and a second generation is stable
    assert reloaded.to_list() == original.to_list()
    assert ScheduleRegistry.from_list(reloaded.to_list()).to_list() == original.to_list()


def test_existing_copy_behaviour_is_unchanged():
    item = sample_tasks()[0]
    relabelled = item.with_labels(env="dev")
    assert relabelled.labels == {"team": "ops", "env": "dev"} and item.labels["env"] == "prod"
    repayload = item.with_payload([2], {"y": 2})
    assert repayload.args == (2,) and repayload.kwargs == {"y": 2}
    assert repayload.to_dict()["args"] == [2]
