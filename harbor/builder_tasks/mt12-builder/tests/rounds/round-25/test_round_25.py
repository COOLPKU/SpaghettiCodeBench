import dataclasses


def test_json_schema_projects_arrays():
    from fieldwire import json_schema

    @dataclasses.dataclass
    class Row:
        tags: list[str]
        grid: list[list[int]]

    properties = json_schema(Row)["properties"]
    assert properties["tags"] == {"type": "array", "items": {"type": "string"}}
    assert properties["grid"] == {
        "type": "array",
        "items": {"type": "array", "items": {"type": "integer"}},
    }
