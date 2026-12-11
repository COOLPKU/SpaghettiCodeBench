import dataclasses


def test_json_schema_can_close_the_root_object():
    from fieldwire import json_schema

    @dataclasses.dataclass
    class Row:
        item_id: int
        note: str = "n"

    closed = json_schema(Row, additional_properties=False)
    assert closed["additionalProperties"] is False
    assert json_schema(Row)["properties"]["item_id"] == {"type": "integer"}
