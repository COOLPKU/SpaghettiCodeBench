import dataclasses


def test_json_schema_reports_required_in_declaration_order():
    from fieldwire import json_schema

    @dataclasses.dataclass
    class Row:
        item_id: int
        note: str = "n"
        ratio: float = 0.0

    assert json_schema(Row)["required"] == ["item_id"]

    @dataclasses.dataclass
    class Empty:
        pass

    assert json_schema(Empty)["required"] == []
