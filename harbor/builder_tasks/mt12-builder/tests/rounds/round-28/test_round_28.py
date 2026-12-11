import dataclasses


def test_json_schema_references_nested_models():
    from fieldwire import json_schema

    @dataclasses.dataclass
    class Child:
        zip_code: int

    @dataclasses.dataclass
    class Parent:
        child: Child
        tags: list[Child]

    schema = json_schema(Parent)
    assert schema["properties"]["child"] == {"$ref": "#/$defs/Child"}
    assert schema["properties"]["tags"] == {
        "type": "array",
        "items": {"$ref": "#/$defs/Child"},
    }
    assert schema["$defs"]["Child"]["properties"]["zip_code"] == {"type": "integer"}
