import pytest


def test_cron_field_rejects_out_of_bounds_values() -> None:
    from skedlite import parse_cron_field

    assert parse_cron_field("0-59", 0, 59) == set(range(60))

    for bad, high in (("60", 59), ("50-60", 59), ("0-5", 3)):
        with pytest.raises(ValueError):
            parse_cron_field(bad, 0, high)

    with pytest.raises(ValueError):
        parse_cron_field("0-3/1", 1, 59)
