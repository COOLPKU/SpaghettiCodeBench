import pytest


def test_multiple_attributes_keep_declaration_order():
    from entitydsl import parse

    model = parse("entity P { a: text; active: bool = false; }")
    assert [a.name for a in model.entities[0].attributes] == ["a", "active"]
    assert model.entities[0].attributes[1].default is False
