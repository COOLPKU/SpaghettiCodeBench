import pytest


def test_parse_path_reads_a_source_file(tmp_path):
    from entitydsl import parse_path

    location = tmp_path / "sample.dsl"
    location.write_text("entity P { name: text; }\n", encoding="utf-8")
    model = parse_path(location)
    assert model.source_name == str(location)
    assert model.entities[0].attributes[0].name == "name"
