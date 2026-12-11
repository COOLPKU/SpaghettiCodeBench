import pytest


def test_walk_yields_attributes_after_their_entity():
    from entitydsl import parse, walk

    model = parse("entity P { a: text; b: int; }")
    assert [node.name for node in walk(model)] == ["P", "a", "b"]
