import pytest


def test_cron_field_parses_ascending_ranges() -> None:
    from skedlite import parse_cron_field

    assert parse_cron_field("2-4", 0, 59) == {2, 3, 4}
    assert parse_cron_field("10-10", 0, 59) == {10}

    for bad in ("4-2", "a-b", "1-"):
        with pytest.raises(ValueError):
            parse_cron_field(bad, 0, 59)
