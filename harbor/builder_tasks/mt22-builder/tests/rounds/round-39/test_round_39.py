import pytest


def test_weekday_field_accepts_names() -> None:
    from skedlite import parse_weekday_field

    assert parse_weekday_field("*") == set(range(7))
    assert parse_weekday_field("mon-fri") == {0, 1, 2, 3, 4}
    assert parse_weekday_field("SAT,SUN") == {5, 6}
    assert parse_weekday_field("Monday") == {0}
    assert parse_weekday_field("1") == {1}

    for bad in ("funday", "7", "-1", "fri-mon"):
        with pytest.raises(ValueError):
            parse_weekday_field(bad)
