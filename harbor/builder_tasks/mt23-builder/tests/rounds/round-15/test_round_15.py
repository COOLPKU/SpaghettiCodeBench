import pytest


def test_one_entity_is_parsed():
    from entitydsl import parse

    model = parse("entity P")
    assert [entity.name for entity in model.entities] == ["P"]
