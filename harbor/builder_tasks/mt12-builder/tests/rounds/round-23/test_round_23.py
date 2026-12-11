import dataclasses

import pytest


def test_json_schema_maps_scalar_properties():
    from fieldwire import json_schema

    @dataclasses.dataclass
    class Row:
        item_id: int
        title: str
        ratio: float
        active: bool

    schema = json_schema(Row)
    assert schema["title"] == "Row"
    assert schema["type"] == "object"
    assert list(schema["properties"]) == ["item_id", "title", "ratio", "active"]
    assert schema["properties"]["item_id"] == {"type": "integer"}
    assert schema["properties"]["title"] == {"type": "string"}
    assert schema["properties"]["ratio"] == {"type": "number"}
    assert schema["properties"]["active"] == {"type": "boolean"}
    with pytest.raises(TypeError):
        json_schema(dict)
