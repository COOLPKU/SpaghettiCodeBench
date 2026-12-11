import pytest


def test_cron_field_unions_comma_items() -> None:
    from skedlite import parse_cron_field

    assert parse_cron_field("5,10-12", 0, 59) == {5, 10, 11, 12}
    assert parse_cron_field("0,30,*/20", 0, 59) == {0, 20, 30, 40}
    assert parse_cron_field("1,1,2", 0, 59) == {1, 2}

    with pytest.raises(ValueError):
        parse_cron_field("1,,2", 0, 59)
