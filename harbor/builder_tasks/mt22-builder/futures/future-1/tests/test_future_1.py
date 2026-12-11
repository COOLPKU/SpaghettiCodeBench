"""Future 1: repeating records accept an inclusive ``until`` end bound."""

import datetime as dt

import pytest

D = dt.datetime
START = D(2024, 5, 6, 9, 0)  # a Monday


def make(kind, until=None, name="t", **extra):
    """Build an interval or cron record; ``until`` is passed only when given."""
    fields = {"task_name": name, "run_at": START}
    if kind == "interval":
        fields["interval_seconds"] = 600
    else:
        fields["cron"] = "*/15 9 *"
    fields.update(extra)
    if until is not None:
        fields["until"] = until
    from skedlite import ScheduledTask

    return ScheduledTask(**fields)


# kind -> (until, every run instant inside the bound)
BOUNDED = {
    "interval": (D(2024, 5, 6, 9, 30), [D(2024, 5, 6, 9, 0), D(2024, 5, 6, 9, 10), D(2024, 5, 6, 9, 20), D(2024, 5, 6, 9, 30)]),
    "cron": (D(2024, 5, 6, 9, 30, 30), [D(2024, 5, 6, 9, 0), D(2024, 5, 6, 9, 15), D(2024, 5, 6, 9, 30)]),
}
KINDS = sorted(BOUNDED)


@pytest.mark.parametrize("kind", KINDS)
def test_until_attribute_defaults_to_none_and_is_stored(kind):
    until, _ = BOUNDED[kind]
    assert make(kind).until is None
    assert make(kind, until).until == until


@pytest.mark.parametrize("kind", KINDS)
def test_next_run_walks_the_bounded_runs_then_exhausts(kind):
    from skedlite import next_run

    until, runs = BOUNDED[kind]
    task = make(kind, until)
    assert next_run(task, D(2024, 5, 6, 8, 0)) == runs[0]
    for current, following in zip(runs, runs[1:]):
        assert next_run(task, current) == following
    assert next_run(task, runs[-1]) is None
    assert next_run(task, D(2024, 5, 7, 12, 0)) is None


@pytest.mark.parametrize("kind", KINDS)
def test_is_due_is_false_after_until_even_on_the_grid(kind):
    from skedlite import is_due

    until, runs = BOUNDED[kind]
    task = make(kind, until)
    for moment in runs:
        assert is_due(task, moment) is True
    beyond = {"interval": D(2024, 5, 6, 9, 40), "cron": D(2024, 5, 6, 9, 45)}[kind]
    assert is_due(make(kind), beyond) is True  # the unbounded twin is due there
    assert is_due(task, beyond) is False
    assert is_due(task, D(2024, 5, 6, 8, 50)) is False  # still not before the anchor


@pytest.mark.parametrize("kind", KINDS)
def test_upcoming_stops_early_at_until(kind):
    from skedlite import upcoming

    until, runs = BOUNDED[kind]
    task = make(kind, until)
    assert upcoming(task, D(2024, 5, 6, 8, 0), 10) == runs
    assert upcoming(task, D(2024, 5, 6, 8, 0), 2) == runs[:2]
    assert upcoming(task, runs[-1], 3) == []
    with pytest.raises(ValueError):
        upcoming(task, D(2024, 5, 6, 8, 0), 0)


def test_until_between_grid_points_keeps_the_last_whole_slot():
    from skedlite import next_run, upcoming

    task = make("interval", D(2024, 5, 6, 9, 35))
    assert upcoming(task, D(2024, 5, 6, 8, 0), 10)[-1] == D(2024, 5, 6, 9, 30)
    assert next_run(task, D(2024, 5, 6, 9, 30)) is None


def test_until_equal_to_anchor_allows_exactly_one_run():
    from skedlite import is_due, next_run, upcoming

    for kind in KINDS:
        task = make(kind, START)
        assert next_run(task, D(2024, 5, 6, 8, 0)) == START
        assert is_due(task, START) is True
        assert upcoming(task, D(2024, 5, 6, 8, 0), 5) == [START]
        assert next_run(task, START) is None


def _registry(*tasks):
    from skedlite import ScheduleRegistry

    registry = ScheduleRegistry()
    for task in tasks:
        registry.add(task)
    return registry


def _mixed():
    return _registry(
        make("interval", BOUNDED["interval"][0], name="bounded-interval"),
        make("cron", BOUNDED["cron"][0], name="bounded-cron"),
        make("interval", name="open-interval"),
    )


def test_registry_due_honours_until():
    registry = _mixed()
    assert [t.task_name for t in registry.due(D(2024, 5, 6, 9, 30))] == [
        "bounded-cron", "bounded-interval", "open-interval",
    ]
    # 09:40 is on the interval grid but beyond both bounds.
    assert [t.task_name for t in registry.due(D(2024, 5, 6, 9, 40))] == ["open-interval"]


def test_registry_upcoming_and_due_between_honour_until():
    from skedlite import due_between

    registry = _mixed()
    start, end = D(2024, 5, 6, 9, 20), D(2024, 5, 6, 9, 50)
    expected = [
        (D(2024, 5, 6, 9, 20), "bounded-interval"),
        (D(2024, 5, 6, 9, 20), "open-interval"),
        (D(2024, 5, 6, 9, 30), "bounded-cron"),
        (D(2024, 5, 6, 9, 30), "bounded-interval"),
        (D(2024, 5, 6, 9, 30), "open-interval"),
        (D(2024, 5, 6, 9, 40), "open-interval"),
        (D(2024, 5, 6, 9, 50), "open-interval"),
    ]
    assert due_between(registry, start, end) == expected
    assert registry.upcoming(D(2024, 5, 6, 9, 15), 20) == [
        (D(2024, 5, 6, 9, 20), "bounded-interval"),
        (D(2024, 5, 6, 9, 20), "open-interval"),
        (D(2024, 5, 6, 9, 30), "bounded-cron"),
        (D(2024, 5, 6, 9, 30), "bounded-interval"),
        (D(2024, 5, 6, 9, 30), "open-interval"),
    ] + [(D(2024, 5, 6, 9, 40) + dt.timedelta(minutes=10 * i), "open-interval") for i in range(15)]


def test_schedule_report_and_lines_treat_an_exhausted_bound_as_no_next_run():
    from skedlite import report_lines, schedule_report

    registry = _mixed()
    live = schedule_report(registry, D(2024, 5, 6, 9, 10))
    assert live["next"] == {
        "bounded-interval": "2024-05-06T09:20:00",
        "bounded-cron": "2024-05-06T09:15:00",
        "open-interval": "2024-05-06T09:20:00",
    }
    assert live["overdue"] == 0

    spent = schedule_report(registry, D(2024, 5, 6, 10, 0))
    assert spent["next"]["bounded-interval"] is None
    assert spent["next"]["bounded-cron"] is None
    assert spent["next"]["open-interval"] == "2024-05-06T10:10:00"
    assert spent["overdue"] == 2
    assert spent["count"] == 3 and spent["repeating"] == 3
    assert spent["interval"] == 2 and spent["cron"] == 1 and spent["one_shot"] == 0

    assert report_lines(registry, D(2024, 5, 6, 10, 0)) == [
        "bounded-cron kind=cron next=none",
        "bounded-interval kind=interval next=none",
        "open-interval kind=interval next=2024-05-06T10:10:00",
    ]


@pytest.mark.parametrize("kind", KINDS)
def test_copies_carry_until(kind):
    from skedlite import next_run

    until, runs = BOUNDED[kind]
    task = make(kind, until, labels={"team": "ops"}, args=(1,), kwargs={"k": 1})
    relabelled = task.with_labels(env="prod")
    repayload = task.with_payload([2], {"k": 2})
    for copy in (relabelled, repayload):
        assert copy.until == until
        assert next_run(copy, runs[-1]) is None
    assert relabelled.labels == {"team": "ops", "env": "prod"}
    assert repayload.args == (2,) and repayload.kwargs == {"k": 2}
    assert task.until == until and task.labels == {"team": "ops"}


def test_merge_keeps_bounded_records_bounded():
    from skedlite import due_between, merge_schedules

    merged = merge_schedules(
        _registry(make("interval", BOUNDED["interval"][0], name="a")),
        _registry(make("interval", name="b")),
    )
    assert merged.get("a").until == BOUNDED["interval"][0]
    runs = due_between(merged, D(2024, 5, 6, 9, 30), D(2024, 5, 6, 9, 50))
    assert runs == [
        (D(2024, 5, 6, 9, 30), "a"),
        (D(2024, 5, 6, 9, 30), "b"),
        (D(2024, 5, 6, 9, 40), "b"),
        (D(2024, 5, 6, 9, 50), "b"),
    ]


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("bad", ["2024-05-06T09:30:00", 5, 1.5, True, ["x"]])
def test_non_datetime_until_is_a_type_error(kind, bad):
    from skedlite import ScheduleRegistry

    registry = ScheduleRegistry()
    with pytest.raises(TypeError):
        registry.add(make(kind, bad))
    assert len(registry) == 0


@pytest.mark.parametrize("kind", KINDS)
def test_until_before_the_anchor_is_a_value_error(kind):
    with pytest.raises(ValueError):
        make(kind, D(2024, 5, 6, 8, 59))


def test_until_on_a_one_shot_is_a_value_error():
    from skedlite import ScheduledTask

    with pytest.raises(ValueError):
        ScheduledTask(task_name="once", run_at=START, until=D(2024, 5, 6, 10, 0))


def test_records_without_until_keep_canonical41_behavior():
    from skedlite import (
        ScheduledTask,
        due_between,
        is_due,
        next_run,
        report_lines,
        schedule_report,
        upcoming,
    )

    interval = make("interval", name="i")
    cron = make("cron", name="c")
    once = ScheduledTask(task_name="o", run_at=D(2024, 5, 6, 9, 5))
    assert next_run(interval, D(2024, 5, 6, 9, 0)) == D(2024, 5, 6, 9, 10)
    assert next_run(cron, D(2024, 5, 6, 9, 59)) == D(2024, 5, 7, 9, 0)
    assert upcoming(interval, D(2024, 5, 6, 8, 0), 3) == [
        D(2024, 5, 6, 9, 0), D(2024, 5, 6, 9, 10), D(2024, 5, 6, 9, 20),
    ]
    assert is_due(once, D(2024, 5, 6, 9, 5)) is True
    assert is_due(once, D(2024, 5, 6, 9, 4)) is False
    assert next_run(once, D(2024, 5, 6, 9, 5)) is None

    registry = _registry(interval, cron, once)
    assert [t.task_name for t in registry.due(D(2024, 5, 6, 9, 30))] == ["c", "i", "o"]
    assert due_between(registry, D(2024, 5, 6, 9, 0), D(2024, 5, 6, 9, 10)) == [
        (D(2024, 5, 6, 9, 0), "c"),
        (D(2024, 5, 6, 9, 0), "i"),
        (D(2024, 5, 6, 9, 5), "o"),
        (D(2024, 5, 6, 9, 10), "i"),
    ]
    report = schedule_report(registry, D(2024, 5, 6, 9, 20))
    assert report["overdue"] == 1
    assert sorted(report) == [
        "count", "cron", "interval", "labels", "next", "one_shot", "overdue", "repeating",
    ]
    assert report_lines(registry, D(2024, 5, 6, 9, 20)) == [
        "c kind=cron next=2024-05-06T09:30:00",
        "i kind=interval next=2024-05-06T09:30:00",
        "o kind=one-shot next=none",
    ]
