import datetime


def test_merge_accepts_any_number_of_registries() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask, merge_schedules

    def build(name):
        registry = ScheduleRegistry()
        registry.add(ScheduledTask(name, run_at=datetime.datetime(2024, 5, 6, 9, 0)))
        return registry

    first = build("one")
    second = build("two")
    third = ScheduleRegistry()
    third.add(ScheduledTask("one", run_at=datetime.datetime(2024, 5, 6, 10, 0)))
    third.add(ScheduledTask("three", run_at=datetime.datetime(2024, 5, 6, 11, 0)))

    merged = merge_schedules(first, second, third)

    assert merged.names == ["one", "two", "three"]
    assert merged.get("one").run_at == datetime.datetime(2024, 5, 6, 9, 0)
    assert merge_schedules().names == []
