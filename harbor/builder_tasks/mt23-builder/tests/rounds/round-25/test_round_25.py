import pytest


def test_model_records_its_source_name():
    from entitydsl import parse

    assert parse("entity P {}", source_name="sample.dsl").source_name == "sample.dsl"
    assert parse("entity P {}").source_name == "<string>"
