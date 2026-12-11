import pytest


def test_string_defaults_are_parsed():
    from entitydsl import parse

    attribute = parse('entity P { name: text = "Ada"; }').entities[0].attributes[0]
    assert attribute.default == "Ada"
