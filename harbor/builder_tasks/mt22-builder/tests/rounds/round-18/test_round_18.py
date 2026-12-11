import pytest


def test_cron_field_parses_wildcard_and_single_value() -> None:
    from skedlite import parse_cron_field

    assert parse_cron_field("*", 0, 5) == {0, 1, 2, 3, 4, 5}
    assert parse_cron_field(" 3 ", 0, 59) == {3}
    assert parse_cron_field("23", 0, 23) == {23}

    for bad in ("x", "", "* *"):
        with pytest.raises(ValueError):
            parse_cron_field(bad, 0, 59)
