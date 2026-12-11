"""Future 4: schema_leaf_paths follows local $ref definitions to encoded leaf paths."""

import dataclasses
import typing

import fieldwire


def require(name):
    try:
        return getattr(fieldwire, name)
    except AttributeError:
        raise AssertionError(
            f"fieldwire.{name} is missing: the future capability is not implemented"
        ) from None


def test_leaf_paths_follow_nested_refs_with_encoded_segments():
    schema_leaf_paths = require("schema_leaf_paths")

    @dataclasses.dataclass
    class Child:
        value: int
        amount: int = dataclasses.field(metadata={"encode_name": "amt"})

    @dataclasses.dataclass
    class Parent:
        item_id: int = dataclasses.field(metadata={"encode_name": "itemId"})
        child: Child = dataclasses.field(default=None)
        rows: list[Child] = dataclasses.field(default_factory=list)
        tags: dict[str, int] = dataclasses.field(default_factory=dict)
        labels: list[str] = dataclasses.field(default_factory=list)
        lookup: dict[str, Child] = dataclasses.field(default_factory=dict)
        note: typing.Optional[str] = None

    assert schema_leaf_paths(Parent) == (
        "itemId",
        "child.value",
        "child.amt",
        "rows.value",
        "rows.amt",
        "tags.*",
        "labels",
        "lookup.*.value",
        "lookup.*.amt",
        "note",
    )
    assert schema_leaf_paths(Parent) == schema_leaf_paths(Parent)


def test_leaf_paths_apply_rename_styles():
    schema_leaf_paths = require("schema_leaf_paths")
    wire = fieldwire.wire

    @wire(rename="camel")
    @dataclasses.dataclass
    class Camel:
        item_id: int
        plain_field: str = ""

    assert schema_leaf_paths(Camel) == ("itemId", "plainField")

    @wire(rename="kebab")
    @dataclasses.dataclass
    class Kebab:
        item_id: int
        optional_value: typing.Optional[int] = None

    assert schema_leaf_paths(Kebab) == ("item-id", "optional-value")


def test_leaf_paths_accept_instances_and_terminate_recursive_models():
    schema_leaf_paths = require("schema_leaf_paths")

    @dataclasses.dataclass
    class Node:
        name: str
        next: typing.Optional[object] = None

    dataclasses.fields(Node)[1].type = typing.Optional[Node]
    # Whether the root's own definition counts as "already expanded" is not published:
    # only termination, first-field order, deduplication and class/instance parity are pinned.
    root_paths = schema_leaf_paths(Node)
    assert root_paths[0] == "name" and len(root_paths) == len(set(root_paths))
    assert all(path == "name" or path.endswith(".name") for path in root_paths), root_paths
    assert schema_leaf_paths(Node(name="root")) == root_paths

    @dataclasses.dataclass
    class Link:
        label: str
        after: typing.Optional[object] = None

    dataclasses.fields(Link)[1].type = typing.Optional[Link]

    @dataclasses.dataclass
    class Holder:
        head_ref: Link = dataclasses.field(metadata={"encode_name": "head"})

    # The reference to Link is expanded once under "head"; inside it the reference is active.
    assert schema_leaf_paths(Holder) == ("head.label",)
    assert schema_leaf_paths(Holder(Link("x"))) == ("head.label",)

    @dataclasses.dataclass
    class Left:
        left_name: str
        right_ref: typing.Optional[object] = dataclasses.field(
            default=None, metadata={"encode_name": "right"}
        )

    @dataclasses.dataclass
    class Right:
        right_name: str
        left_ref: typing.Optional[object] = dataclasses.field(
            default=None, metadata={"encode_name": "left"}
        )

    dataclasses.fields(Left)[1].type = typing.Optional[Right]
    dataclasses.fields(Right)[1].type = typing.Optional[Left]

    @dataclasses.dataclass
    class Entry:
        start: Left

    assert schema_leaf_paths(Entry) == ("start.left_name", "start.right.right_name")


def test_leaf_paths_reject_non_models_and_report_unsupported_fields():
    schema_leaf_paths = require("schema_leaf_paths")

    for bad in (dict, 3, object()):
        try:
            schema_leaf_paths(bad)
        except TypeError:
            pass
        else:
            raise AssertionError(f"schema_leaf_paths({bad!r}) did not raise TypeError")

    @dataclasses.dataclass
    class Broken:
        payload: object

    try:
        schema_leaf_paths(Broken)
    except ValueError as exc:
        assert "payload" in str(exc), exc
    else:
        raise AssertionError("schema_leaf_paths accepted an unsupported annotation")


def test_canonical_schema_and_pointer_regression():
    from fieldwire import json_schema, resolve_pointer, validate_local_refs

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
    assert resolve_pointer(schema, "/$defs/Child/properties/zip_code") == {
        "type": "integer"
    }
    assert validate_local_refs(schema) == ()


def main():
    test_leaf_paths_follow_nested_refs_with_encoded_segments()
    test_leaf_paths_apply_rename_styles()
    test_leaf_paths_accept_instances_and_terminate_recursive_models()
    test_leaf_paths_reject_non_models_and_report_unsupported_fields()
    test_canonical_schema_and_pointer_regression()


if __name__ == "__main__":
    main()
    print("future-4: ok")
