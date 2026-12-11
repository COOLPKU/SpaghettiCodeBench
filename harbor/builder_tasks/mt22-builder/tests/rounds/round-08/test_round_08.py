import datetime


def test_registry_membership_and_names() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask

    registry = ScheduleRegistry()
    registry.add(ScheduledTask("beta", run_at=datetime.datetime(2024, 5, 6, 9, 0)))
    registry.add(ScheduledTask("alpha", run_at=datetime.datetime(2024, 5, 6, 9, 30)))

    assert "beta" in registry
    assert "missing" not in registry
    assert registry.names == ["beta", "alpha"]

    registry.names.append("injected")
    assert registry.names == ["beta", "alpha"]
