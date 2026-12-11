import pytest


def test_entity_spans_are_recorded():
    from entitydsl import parse

    entity = parse("entity P {}").entities[0]
    assert (entity.start, entity.end) == (0, 11)
