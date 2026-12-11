import pytest


def test_model_serializes_to_plain_dicts():
    from entitydsl import parse, to_dict

    record = to_dict(parse("entity P { name: text; }"))
    assert record["source_name"] == "<string>"
    entity = record["entities"][0]
    assert entity["name"] == "P"
    assert entity["attributes"][0]["name"] == "name"
    assert entity["attributes"][0]["type"] == "text"
