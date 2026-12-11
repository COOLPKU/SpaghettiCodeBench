import dataclasses
import typing


def test_json_schema_terminates_recursive_model_graphs():
    from fieldwire import json_schema

    @dataclasses.dataclass
    class Node:
        name: str
        next: typing.Optional[object] = None

    dataclasses.fields(Node)[1].type = typing.Optional[Node]
    schema = json_schema(Node)
    assert schema["properties"]["next"] == {
        "anyOf": [{"$ref": "#/$defs/Node"}, {"type": "null"}]
    }
    assert schema["$defs"]["Node"]["properties"]["next"] == schema["properties"]["next"]
