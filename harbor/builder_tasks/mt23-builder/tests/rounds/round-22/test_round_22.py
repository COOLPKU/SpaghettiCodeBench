import pytest


def test_attributed_entities_keep_declaration_order():
    from entitydsl import parse

    model = parse("entity A { a: text; } entity B { b: int; }")
    assert [entity.name for entity in model.entities] == ["A", "B"]
    assert [[a.name for a in entity.attributes] for entity in model.entities] == [["a"], ["b"]]
