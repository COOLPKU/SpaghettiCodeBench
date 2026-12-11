import dataclasses

import pytest


def test_json_schema_names_unsupported_fields():
    from fieldwire import json_schema

    @dataclasses.dataclass
    class Row:
        payload: object

    with pytest.raises(ValueError, match="payload"):
        json_schema(Row)

    @dataclasses.dataclass
    class Child:
        flag: complex

    @dataclasses.dataclass
    class Parent:
        child: Child

    with pytest.raises(ValueError, match="flag"):
        json_schema(Parent)
