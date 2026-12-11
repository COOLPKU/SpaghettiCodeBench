import pytest


def test_boolean_defaults_are_parsed():
    from entitydsl import parse

    model = parse("entity P { active: bool = true; }")
    assert model.entities[0].attributes[0].default is True
