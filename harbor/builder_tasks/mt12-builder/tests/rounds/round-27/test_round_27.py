import dataclasses


def test_json_schema_projects_typed_mappings():
    from fieldwire import json_schema

    @dataclasses.dataclass
    class Row:
        scores: dict[str, int]
        groups: dict[str, list[str]]

    properties = json_schema(Row)["properties"]
    assert properties["scores"] == {
        "type": "object",
        "additionalProperties": {"type": "integer"},
    }
    assert properties["groups"] == {
        "type": "object",
        "additionalProperties": {"type": "array", "items": {"type": "string"}},
    }
