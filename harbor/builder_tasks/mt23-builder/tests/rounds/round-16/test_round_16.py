import pytest


def test_empty_bodies_are_consumed():
    from entitydsl import parse

    model = parse("entity P {} entity Q {}")
    assert [entity.name for entity in model.entities] == ["P", "Q"]
    assert [entity.attributes for entity in model.entities] == [[], []]
