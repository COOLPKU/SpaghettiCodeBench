import dataclasses
import typing


def test_json_schema_projects_optional_unions():
    from fieldwire import json_schema

    @dataclasses.dataclass
    class Row:
        count: int | None
        note: typing.Optional[str]

    properties = json_schema(Row)["properties"]
    assert properties["count"] == {"anyOf": [{"type": "integer"}, {"type": "null"}]}
    assert properties["note"] == {"anyOf": [{"type": "string"}, {"type": "null"}]}
