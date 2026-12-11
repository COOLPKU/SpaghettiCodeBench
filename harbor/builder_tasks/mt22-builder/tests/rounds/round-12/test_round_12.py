import datetime


def test_merge_keeps_left_order_and_first_duplicate() -> None:
    from skedlite import ScheduleRegistry, ScheduledTask, merge_schedules

    left = ScheduleRegistry()
    right = ScheduleRegistry()
    left.add(
        ScheduledTask(
            "shared",
            run_at=datetime.datetime(2024, 5, 6, 9, 0),
            labels={"side": "left"},
        )
    )
    left.add(ScheduledTask("left-only", run_at=datetime.datetime(2024, 5, 6, 10, 0)))
    right.add(
        ScheduledTask(
            "shared",
            run_at=datetime.datetime(2024, 5, 6, 9, 0),
            labels={"side": "right"},
        )
    )
    right.add(ScheduledTask("right-only", run_at=datetime.datetime(2024, 5, 6, 11, 0)))

    merged = merge_schedules(left, right)

    assert merged.names == ["shared", "left-only", "right-only"]
    assert merged.get("shared").labels == {"side": "left"}
    assert left.names == ["shared", "left-only"]
    assert right.names == ["shared", "right-only"]
