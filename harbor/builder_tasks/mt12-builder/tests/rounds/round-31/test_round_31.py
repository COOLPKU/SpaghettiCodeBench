import dataclasses
import typing


def test_json_schema_projects_literal_enums():
    from fieldwire import json_schema

    @dataclasses.dataclass
    class Row:
        mode: typing.Literal["fast", "slow"]
        level: typing.Literal[1, 2]

    properties = json_schema(Row)["properties"]
    assert properties["mode"] == {"enum": ["fast", "slow"]}
    assert properties["level"] == {"enum": [1, 2]}
