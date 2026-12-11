"""Future 2: registry pause/resume skips tasks in every registry-level query."""

import datetime as dt

import pytest

D = dt.datetime
MON = D(2024, 5, 6)


def at(hour, minute=0, day=6):
    return D(2024, 5, day, hour, minute)


def make(name, **extra):
    from skedlite import ScheduledTask

    fields = {"task_name": name, "run_at": at(9)}
    fields.update(extra)
    return ScheduledTask(**fields)


def build(*pause):
    """beta(interval) alpha(cron) once(consumed) done(consumed) late(future)."""
    from skedlite import ScheduleRegistry

    registry = ScheduleRegistry()
    registry.add(make("beta", interval_seconds=600, labels={"team": "ops"}))
    registry.add(make("alpha", cron="*/30 9-10 *"))
    registry.add(make("once"))
    registry.add(make("done", run_at=at(8)))
    registry.add(make("late", run_at=at(12)))
    for name in pause:
        registry.pause(name)
    return registry


def names(tasks):
    return [task.task_name for task in tasks]


def test_pause_returns_the_task_and_lists_names_in_registration_order():
    registry = build()
    assert registry.paused == []
    assert registry.pause("alpha") is registry.get("alpha")
    assert registry.pause("beta") is registry.get("beta")
    assert registry.paused == ["beta", "alpha"]
    registry.paused.append("late")  # fresh list: mutating it changes nothing
    assert registry.paused == ["beta", "alpha"]
    assert registry.resume("alpha") is registry.get("alpha")
    assert registry.paused == ["beta"]


def test_pause_and_resume_are_idempotent():
    registry = build("beta")
    registry.pause("beta")
    assert registry.paused == ["beta"]
    registry.resume("alpha")  # never paused: a no-op
    assert registry.paused == ["beta"]
    registry.resume("beta")
    registry.resume("beta")
    assert registry.paused == []


@pytest.mark.parametrize("method", ["pause", "resume"])
def test_unknown_names_raise_key_error_and_change_nothing(method):
    registry = build("beta")
    before = (registry.names, registry.paused, len(registry))
    with pytest.raises(KeyError) as info:
        getattr(registry, method)("missing")
    assert "missing" in str(info.value)
    assert (registry.names, registry.paused, len(registry)) == before


def test_registry_due_skips_paused_tasks():
    assert names(build().due(at(9, 30))) == ["done", "alpha", "beta", "once"]
    assert names(build("beta", "once").due(at(9, 30))) == ["done", "alpha"]
    registry = build("beta", "once")
    registry.resume("beta")
    assert names(registry.due(at(9, 30))) == ["done", "alpha", "beta"]


def test_registry_upcoming_skips_paused_tasks_before_truncating():
    assert build().upcoming(at(9), 4) == [
        (at(9, 10), "beta"),
        (at(9, 20), "beta"),
        (at(9, 30), "alpha"),
        (at(9, 30), "beta"),
    ]
    assert build("beta", "once").upcoming(at(9), 4) == [
        (at(9, 30), "alpha"),
        (at(10), "alpha"),
        (at(10, 30), "alpha"),
        (at(12), "late"),
    ]
    with pytest.raises(ValueError):
        build("beta").upcoming(at(9), 0)


def test_due_between_skips_paused_tasks():
    from skedlite import due_between

    full = [
        (at(9), "alpha"),
        (at(9), "beta"),
        (at(9), "once"),
        (at(9, 10), "beta"),
        (at(9, 20), "beta"),
        (at(9, 30), "alpha"),
        (at(9, 30), "beta"),
    ]
    assert due_between(build(), at(9), at(9, 30)) == full
    assert due_between(build("beta", "once"), at(9), at(9, 30)) == [
        (at(9), "alpha"),
        (at(9, 30), "alpha"),
    ]
    with pytest.raises(ValueError):
        due_between(build("beta"), at(10), at(9))
    with pytest.raises(TypeError):
        due_between(build("beta"), "09:00", at(9))


def test_report_keeps_counts_and_labels_but_pauses_next_and_overdue():
    from skedlite import schedule_report

    open_report = schedule_report(build(), at(10))
    assert open_report["next"] == {
        "beta": "2024-05-06T10:10:00",
        "alpha": "2024-05-06T10:30:00",
        "once": None,
        "done": None,
        "late": "2024-05-06T12:00:00",
    }
    assert open_report["overdue"] == 2

    report = schedule_report(build("beta", "once"), at(10))
    assert report["next"] == {
        "beta": None,
        "alpha": "2024-05-06T10:30:00",
        "once": None,
        "done": None,
        "late": "2024-05-06T12:00:00",
    }
    assert report["overdue"] == 1  # only the unpaused consumed one-shot
    for key in ("count", "one_shot", "interval", "cron", "repeating", "labels"):
        assert report[key] == open_report[key]
    assert report["count"] == 5 and report["repeating"] == 2
    assert report["labels"] == ["team"]
    assert schedule_report(build("beta"))["next"] == {}
    with pytest.raises(TypeError):
        schedule_report(build("beta"), "10:00")


def test_report_lines_mark_paused_tasks():
    from skedlite import report_lines

    assert report_lines(build("beta", "once"), at(10)) == [
        "alpha kind=cron next=2024-05-06T10:30:00",
        "beta kind=interval next=paused",
        "done kind=one-shot next=none",
        "late kind=one-shot next=2024-05-06T12:00:00",
        "once kind=one-shot next=paused",
    ]
    assert report_lines(build(), at(10)) == [
        "alpha kind=cron next=2024-05-06T10:30:00",
        "beta kind=interval next=2024-05-06T10:10:00",
        "done kind=one-shot next=none",
        "late kind=one-shot next=2024-05-06T12:00:00",
        "once kind=one-shot next=none",
    ]


def test_pause_leaves_task_level_functions_and_lookups_alone():
    from skedlite import is_due, next_run, upcoming

    registry = build("beta", "once")
    beta = registry.get("beta")
    assert is_due(beta, at(9, 30)) is True
    assert next_run(beta, at(9)) == at(9, 10)
    assert upcoming(beta, at(9), 2) == [at(9, 10), at(9, 20)]
    assert registry.names == ["beta", "alpha", "once", "done", "late"]
    assert len(registry) == 5 and "beta" in registry
    assert names(registry.tasks) == registry.names
    assert names(registry.find("team", "ops")) == ["beta"]
    assert names(registry.select(lambda task: task.kind == "one-shot")) == [
        "once", "done", "late",
    ]


def test_merge_keeps_the_paused_state_of_the_kept_record():
    from skedlite import merge_schedules

    from skedlite import ScheduleRegistry

    def reg(*specs):
        registry = ScheduleRegistry()
        for name, paused in specs:
            registry.add(make(name, interval_seconds=600))
            if paused:
                registry.pause(name)
        return registry

    left = reg(("x", False), ("y", True))
    right = reg(("x", True), ("y", False), ("z", True), ("w", False))
    merged = merge_schedules(left, right)
    # the first registration of a name wins, together with its paused state
    assert merged.names == ["x", "y", "z", "w"]
    assert merged.paused == ["y", "z"]
    assert merged.get("x") is left.get("x") and merged.get("z") is right.get("z")
    assert names(merged.due(at(9, 30))) == ["w", "x"]
    assert left.paused == ["y"] and right.paused == ["x", "z"]
    merged.pause("x")
    merged.resume("y")
    assert left.paused == ["y"] and right.paused == ["x", "z"]
    assert merge_schedules().paused == []


def test_removed_tasks_lose_their_paused_mark():
    registry = build("beta", "once")
    removed = registry.remove("beta")
    assert registry.paused == ["once"]
    registry.add(removed)
    assert registry.paused == ["once"]
    assert "beta" in names(registry.due(at(9, 30)))

    gone = registry.remove_if(lambda task: task.kind == "one-shot")
    assert names(gone) == ["once", "done", "late"]
    assert registry.paused == []
    registry.add(make("once"))
    assert registry.paused == []
    assert "once" in names(registry.due(at(9, 30)))


def test_registry_without_pauses_keeps_canonical41_results():
    from skedlite import due_between, report_lines, schedule_report

    registry = build()
    assert registry.paused == []
    assert names(registry.due(at(9, 30))) == ["done", "alpha", "beta", "once"]
    assert registry.upcoming(at(9), 2) == [(at(9, 10), "beta"), (at(9, 20), "beta")]
    assert len(due_between(registry, at(9), at(9, 30))) == 7
    report = schedule_report(registry, at(10))
    assert sorted(report) == [
        "count", "cron", "interval", "labels", "next", "one_shot", "overdue", "repeating",
    ]
    assert report["overdue"] == 2
    assert len(report_lines(registry, at(10))) == 5
