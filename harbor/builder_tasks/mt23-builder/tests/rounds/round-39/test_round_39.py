import pytest


def test_crlf_sources_parse_like_lf_sources():
    from entitydsl import parse

    model = parse("entity P {}\r\nentity Q {}")
    assert [entity.name for entity in model.entities] == ["P", "Q"]
    assert model.entities[0].start == 0
