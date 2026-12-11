import pytest


def test_attribute_spans_are_recorded():
    from entitydsl import parse

    attribute = parse("entity P { x: text; }").entities[0].attributes[0]
    assert (attribute.start, attribute.end) == (11, 19)
