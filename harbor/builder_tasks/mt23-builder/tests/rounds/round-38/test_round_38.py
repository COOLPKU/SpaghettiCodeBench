import pytest


def test_serialized_records_include_spans():
    from entitydsl import parse, to_dict

    record = to_dict(parse("entity P {}"))
    assert record["entities"][0]["span"] == [0, 11]
