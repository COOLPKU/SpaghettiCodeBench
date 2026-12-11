import pytest


def test_walk_yields_entities_in_order():
    from entitydsl import parse, walk

    model = parse("entity A {} entity B {}")
    assert [node.name for node in walk(model)] == ["A", "B"]
