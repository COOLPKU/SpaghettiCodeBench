"""Future 3: cron records accept a whole-second offset."""

import datetime as dt

import pytest

from skedlite import (
    ScheduledTask,
    ScheduleRegistry,
    cron_fields,
    due_between,
    is_due,
    next_run,
    schedule_report,
    upcoming,
)


def cron_task(offset=None, expression="* * *"):
    kwargs = {"task_name": "c", "run_at": dt.datetime(2024, 5, 6, 9, 0), "cron": expression}
    if offset is not None:
        kwargs["cron_offset_seconds"] = offset
    return ScheduledTask(**kwargs)


def test_offset_defaults_to_zero():
    assert cron_task().cron_offset_seconds == 0


def test_zero_offset_matches_canonical_next_run_and_due():
    task = cron_task(0)
    assert next_run(task, dt.datetime(2024, 5, 6, 8, 0)) == dt.datetime(2024, 5, 6, 9, 0)
    assert is_due(task, dt.datetime(2024, 5, 6, 9, 0)) is True
    assert is_due(task, dt.datetime(2024, 5, 6, 9, 0, 30)) is False


def test_offset_shifts_next_run_by_seconds():
    task = cron_task(30)
    assert next_run(task, dt.datetime(2024, 5, 6, 8, 0)) == dt.datetime(2024, 5, 6, 9, 0, 30)
    assert next_run(task, dt.datetime(2024, 5, 6, 9, 0, 30)) == dt.datetime(2024, 5, 6, 9, 1, 30)


def test_offset_due_only_at_shifted_instant():
    task = cron_task(30)
    assert is_due(task, dt.datetime(2024, 5, 6, 9, 0, 30)) is True
    assert is_due(task, dt.datetime(2024, 5, 6, 9, 1, 30)) is True
    assert is_due(task, dt.datetime(2024, 5, 6, 9, 0, 0)) is False
    assert is_due(task, dt.datetime(2024, 5, 6, 9, 1, 0)) is False


def test_offset_does_not_redefine_field_matching():
    task = cron_task(30, expression="0 * *")
    # The minute field still selects minute 0; the offset only moves the instant.
    assert next_run(task, dt.datetime(2024, 5, 6, 8, 0)) == dt.datetime(2024, 5, 6, 9, 0, 30)
    assert next_run(task, dt.datetime(2024, 5, 6, 9, 0, 30)) == dt.datetime(2024, 5, 6, 10, 0, 30)
    assert is_due(task, dt.datetime(2024, 5, 6, 9, 1, 30)) is False


def test_offset_upcoming_sequence_is_shifted():
    task = cron_task(30)
    runs = upcoming(task, dt.datetime(2024, 5, 6, 8, 0), 3)
    assert runs == [
        dt.datetime(2024, 5, 6, 9, 0, 30),
        dt.datetime(2024, 5, 6, 9, 1, 30),
        dt.datetime(2024, 5, 6, 9, 2, 30),
    ]


def test_offset_larger_than_a_minute_crosses_minutes():
    task = cron_task(90)
    assert next_run(task, dt.datetime(2024, 5, 6, 8, 0)) == dt.datetime(2024, 5, 6, 9, 1, 30)
    assert is_due(task, dt.datetime(2024, 5, 6, 9, 1, 30)) is True
    assert is_due(task, dt.datetime(2024, 5, 6, 9, 0, 30)) is False


def test_offset_propagates_through_copies():
    task = cron_task(30)
    assert task.with_labels(env="prod").cron_offset_seconds == 30
    assert task.with_payload((), {}).cron_offset_seconds == 30


def test_due_between_uses_shifted_instants():
    registry = ScheduleRegistry()
    registry.add(cron_task(30))
    runs = due_between(
        registry, dt.datetime(2024, 5, 6, 9, 0), dt.datetime(2024, 5, 6, 9, 2)
    )
    assert runs == [
        (dt.datetime(2024, 5, 6, 9, 0, 30), "c"),
        (dt.datetime(2024, 5, 6, 9, 1, 30), "c"),
    ]


def test_report_next_uses_shifted_instant():
    registry = ScheduleRegistry()
    registry.add(cron_task(30))
    report = schedule_report(registry, dt.datetime(2024, 5, 6, 8, 0))
    assert report["next"] == {"c": "2024-05-06T09:00:30"}


@pytest.mark.parametrize("bad", [-1, -30])
def test_negative_offset_is_rejected(bad):
    with pytest.raises(ValueError):
        cron_task(bad)


@pytest.mark.parametrize("bad", [1.5, "30", True, None])
def test_non_integer_offset_is_rejected(bad):
    if bad is None:
        # ``None`` is not a valid offset either; it must not silently mean zero.
        with pytest.raises(TypeError):
            ScheduledTask(
                "c", dt.datetime(2024, 5, 6, 9, 0), cron="* * *", cron_offset_seconds=bad
            )
    else:
        with pytest.raises(TypeError):
            cron_task(bad)


def test_field_parsing_is_unchanged():
    task = cron_task(30)
    minutes, hours, weekdays = cron_fields(task)
    assert minutes == frozenset(range(60))
    assert hours == frozenset(range(24))
    assert weekdays == frozenset(range(7))
