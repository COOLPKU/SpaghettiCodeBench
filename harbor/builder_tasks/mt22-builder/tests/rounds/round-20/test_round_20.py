import pytest


def test_cron_field_parses_steps() -> None:
    from skedlite import parse_cron_field

    assert parse_cron_field("*/20", 0, 59) == {0, 20, 40}
    assert parse_cron_field("10-25/5", 0, 59) == {10, 15, 20, 25}
    assert parse_cron_field("*/1", 0, 3) == {0, 1, 2, 3}

    for bad in ("*/0", "*/x", "*/"):
        with pytest.raises(ValueError):
            parse_cron_field(bad, 0, 59)
