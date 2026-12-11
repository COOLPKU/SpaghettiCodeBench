"""Future 5: task priority breaks ties between equal instants everywhere."""

import datetime as dt

import pytest

D = dt.datetime


def at(hour, minute=0):
    return D(2024, 5, 6, hour, minute)


# name, run_at, trigger fields, priority.  Registration order is deliberately
# neither alphabetical nor by priority.
SPECS = [
    ("a-low", at(9), {"interval_seconds": 600}, 0),
    ("d-neg", at(9), {}, -3),
    ("c-high", at(9), {"cron": "*/10 9 *"}, 5),
    ("e-mid", at(9), {"interval_seconds": 1200}, 2),
    ("z-early", at(8), {"interval_seconds": 600}, -10),
    ("b-high", at(9), {"interval_seconds": 600}, 5),
    ("f-late", at(9, 10), {"interval_seconds": 600}, 100),
]


def build(prioritised=True, specs=SPECS):
    from skedlite import ScheduleRegistry, ScheduledTask

    registry = ScheduleRegistry()
    for name, run_at, trigger, priority in specs:
        extra = {"priority": priority} if prioritised else {}
        registry.add(ScheduledTask(task_name=name, run_at=run_at, **trigger, **extra))
    return registry


def due_names(registry, when):
    return [task.task_name for task in registry.due(when)]


def test_priority_attribute_defaults_to_zero_and_is_stored():
    from skedlite import ScheduledTask

    assert ScheduledTask(task_name="t", run_at=at(9)).priority == 0
    for value in (7, -4, 0, 10**6):
        assert ScheduledTask(task_name="t", run_at=at(9), priority=value).priority == value


@pytest.mark.parametrize("bad", [1.5, "1", None, True, False, [1], 2 + 0j])
def test_non_int_priority_is_a_type_error(bad):
    from skedlite import ScheduleRegistry, ScheduledTask

    registry = ScheduleRegistry()
    with pytest.raises(TypeError):
        registry.add(ScheduledTask(task_name="t", run_at=at(9), interval_seconds=60, priority=bad))
    assert len(registry) == 0


def test_registry_due_orders_by_anchor_then_priority_then_name():
    registry = build()
    assert due_names(registry, at(9, 20)) == [
        "z-early", "b-high", "c-high", "e-mid", "a-low", "d-neg", "f-late",
    ]
    # only tasks that are due at the probe instant are ranked
    assert due_names(registry, at(9, 5)) == ["d-neg"]
    assert due_names(registry, at(8, 30)) == ["z-early"]


def test_due_ordering_without_priorities_is_the_canonical41_one():
    registry = build(prioritised=False)
    assert due_names(registry, at(9, 20)) == [
        "z-early", "a-low", "b-high", "c-high", "d-neg", "e-mid", "f-late",
    ]


def test_registry_upcoming_breaks_instant_ties_by_priority_before_truncating():
    registry = build()
    assert registry.upcoming(at(8, 59), 3) == [
        (at(9), "b-high"),
        (at(9), "c-high"),
        (at(9), "e-mid"),
    ]
    assert registry.upcoming(at(8, 59), 9) == [
        (at(9), "b-high"),
        (at(9), "c-high"),
        (at(9), "e-mid"),
        (at(9), "a-low"),
        (at(9), "d-neg"),
        (at(9), "z-early"),
        (at(9, 10), "f-late"),
        (at(9, 10), "b-high"),
        (at(9, 10), "c-high"),
    ]
    with pytest.raises(ValueError):
        registry.upcoming(at(8, 59), 0)


def test_registry_upcoming_without_priorities_is_the_canonical41_one():
    registry = build(prioritised=False)
    assert registry.upcoming(at(8, 59), 4) == [
        (at(9), "a-low"),
        (at(9), "b-high"),
        (at(9), "c-high"),
        (at(9), "d-neg"),
    ]


def test_due_between_breaks_instant_ties_by_priority():
    from skedlite import due_between

    registry = build()
    assert due_between(registry, at(9), at(9, 20)) == [
        (at(9), "b-high"),
        (at(9), "c-high"),
        (at(9), "e-mid"),
        (at(9), "a-low"),
        (at(9), "d-neg"),
        (at(9), "z-early"),
        (at(9, 10), "f-late"),
        (at(9, 10), "b-high"),
        (at(9, 10), "c-high"),
        (at(9, 10), "a-low"),
        (at(9, 10), "z-early"),
        (at(9, 20), "f-late"),
        (at(9, 20), "b-high"),
        (at(9, 20), "c-high"),
        (at(9, 20), "e-mid"),
        (at(9, 20), "a-low"),
        (at(9, 20), "z-early"),
    ]
    assert [name for _, name in due_between(build(False), at(9), at(9))] == [
        "a-low", "b-high", "c-high", "d-neg", "e-mid", "z-early",
    ]
    with pytest.raises(ValueError):
        due_between(registry, at(10), at(9))


def test_instants_still_dominate_priority():
    registry = build()
    pairs = registry.upcoming(at(8, 59), 30)
    assert [moment for moment, _ in pairs] == sorted(moment for moment, _ in pairs)


def test_priority_does_not_change_report_lines_report_or_registration_order():
    from skedlite import report_lines, schedule_report

    registry = build()
    plain = build(prioritised=False)
    assert registry.names == [spec[0] for spec in SPECS]
    assert [task.task_name for task in registry.tasks] == registry.names
    assert report_lines(registry, at(9, 5)) == report_lines(plain, at(9, 5))
    assert [line.split()[0] for line in report_lines(registry, at(9, 5))] == sorted(registry.names)
    assert schedule_report(registry, at(9, 5)) == schedule_report(plain, at(9, 5))


def test_copies_carry_priority_and_merge_keeps_it():
    from skedlite import merge_schedules

    registry = build()
    source = registry.get("c-high")
    assert source.with_labels(env="prod").priority == 5
    assert source.with_payload((1,), {"k": 1}).priority == 5
    assert source.priority == 5 and source.labels == {}

    other = build(specs=[("g-top", at(9), {"interval_seconds": 600}, 50)])
    merged = merge_schedules(other, registry)
    assert due_names(merged, at(9, 20))[:3] == ["z-early", "g-top", "b-high"]
    assert merged.upcoming(at(8, 59), 2) == [(at(9), "g-top"), (at(9), "b-high")]
    assert merged.get("c-high").priority == 5
