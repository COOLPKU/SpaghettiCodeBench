import pytest


def test_empty_input_is_an_empty_model():
    from entitydsl import parse

    model = parse("")
    assert model.entities == []
    assert model.source_name == "<string>"
