"""Future 1: omit_defaults is honored by asdict_shallow, asdict_encoded_shallow and asdict."""

import dataclasses
import typing

import fieldwire


READERS = ("asdict_shallow", "asdict_encoded_shallow", "asdict")


def reader(name):
    try:
        return getattr(fieldwire, name)
    except AttributeError:
        raise AssertionError(f"fieldwire.{name} is missing") from None


def call(name, instance, **options):
    try:
        return reader(name)(instance, **options)
    except TypeError as exc:
        if options and "omit_defaults" in str(exc) and "unexpected keyword" in str(exc):
            raise AssertionError(
                f"fieldwire.{name} does not accept omit_defaults: the future capability is not implemented"
            ) from None
        raise


def models():
    @dataclasses.dataclass
    class Child:
        n: int
        tag: str = "t"

    @fieldwire.wire(rename="camel")
    @dataclasses.dataclass
    class Item:
        item_id: int
        unit_count: int = 1
        note: typing.Optional[str] = None
        label: str = dataclasses.field(default="label-default", metadata={"encode_name": "title"})
        ratio: float = 0.5
        tag_list: list = dataclasses.field(default_factory=list)
        child: object = None
        kids: list = dataclasses.field(default_factory=list)
        by_name: dict = dataclasses.field(default_factory=dict)

    return Child, Item


# Expected keys of the three readers for one field table:
# (python name, encoded name) in declaration order.
NAMES = (
    ("item_id", "itemId"),
    ("unit_count", "unitCount"),
    ("note", "note"),
    ("label", "title"),
    ("ratio", "ratio"),
    ("tag_list", "tagList"),
    ("child", "child"),
    ("kids", "kids"),
    ("by_name", "byName"),
)


def keys_for(reader_name, python_names):
    index = 1 if reader_name == "asdict_encoded_shallow" else 0
    return [pair[index] for pair in NAMES if pair[0] in python_names]


def test_every_reader_drops_only_equal_literal_defaults():
    Child, Item = models()
    equal_label = "".join(["label-", "default"])
    table = [
        # instance, python names that survive omit_defaults=True
        (Item(1), ["item_id", "tag_list", "kids", "by_name"]),
        (
            Item(1, unit_count=2, label=equal_label, ratio=0.5),
            ["item_id", "unit_count", "tag_list", "kids", "by_name"],
        ),
        (
            Item(7, note="n", ratio=0.25, label="other", child=None),
            ["item_id", "note", "label", "ratio", "tag_list", "kids", "by_name"],
        ),
        (
            Item(7, unit_count=1, note=None, tag_list=[], kids=[], by_name={}),
            ["item_id", "tag_list", "kids", "by_name"],
        ),
    ]
    for name in READERS:
        for instance, survivors in table:
            full = call(name, instance)
            trimmed = call(name, instance, omit_defaults=True)
            assert list(full) == keys_for(name, [p for p, _ in NAMES]), (name, list(full))
            assert list(trimmed) == keys_for(name, survivors), (name, instance, list(trimmed))
            explicit_off = call(name, instance, omit_defaults=False)
            assert explicit_off == full and list(explicit_off) == list(full), name


def test_required_and_factory_fields_are_never_omitted_and_factories_do_not_run():
    calls = []

    def factory():
        calls.append(1)
        return []

    @dataclasses.dataclass
    class Box:
        key: int
        items: list = dataclasses.field(default_factory=factory)
        size: int = 0

    box = Box(0, [], 0)
    calls.clear()
    for name in READERS:
        trimmed = call(name, box, omit_defaults=True)
        assert trimmed == {"key": 0, "items": []}, (name, trimmed)
        assert call(name, box) == {"key": 0, "items": [], "size": 0}, name
    assert calls == [], "default factories must not be called"


def test_shallow_readers_keep_value_identity_and_asdict_filters_each_nested_model():
    Child, Item = models()
    child = Child(5)
    kids = [Child(1, "y"), Child(2), Child(3, "t")]
    by_name = {"a": Child(4), "b": Child(9, "z")}
    item = Item(3, child=child, kids=kids, by_name=by_name, tag_list=["x"])

    for name in ("asdict_shallow", "asdict_encoded_shallow"):
        trimmed = call(name, item, omit_defaults=True)
        child_key = keys_for(name, ["child"])[0]
        kids_key = keys_for(name, ["kids"])[0]
        by_key = keys_for(name, ["by_name"])[0]
        tag_key = keys_for(name, ["tag_list"])[0]
        assert trimmed[child_key] is child
        assert trimmed[kids_key] is kids
        assert trimmed[by_key] is by_name
        assert trimmed[tag_key] is item.tag_list
        assert child.tag == "t" and kids[0].tag == "y"

    plain = call("asdict", item, omit_defaults=True)
    assert plain == {
        "item_id": 3,
        "tag_list": ["x"],
        "child": {"n": 5},
        "kids": [{"n": 1, "tag": "y"}, {"n": 2}, {"n": 3}],
        "by_name": {"a": {"n": 4}, "b": {"n": 9, "tag": "z"}},
    }, plain
    assert list(plain) == ["item_id", "tag_list", "child", "kids", "by_name"]
    assert plain["kids"] is not kids and plain["child"] is not child
    assert plain["by_name"] is not by_name
    full = call("asdict", item)
    assert full["child"] == {"n": 5, "tag": "t"}
    assert full["kids"][1] == {"n": 2, "tag": "t"}
    assert full["note"] is None and full["unit_count"] == 1
    # tuples nested inside a model are still converted to new lists
    tupled = Item(1, kids=(Child(8), Child(9, "q")))
    assert call("asdict", tupled, omit_defaults=True)["kids"] == [{"n": 8}, {"n": 9, "tag": "q"}]


def test_keys_follow_aliases_and_instances_are_not_mutated():
    Child, Item = models()
    item = Item(3, unit_count=4, label="custom", note=None)
    snapshot = dataclasses.replace(item)
    encoded = call("asdict_encoded_shallow", item, omit_defaults=True)
    assert encoded == {"itemId": 3, "unitCount": 4, "title": "custom", "tagList": [], "kids": [], "byName": {}}
    assert call("asdict_shallow", item, omit_defaults=True) == {
        "item_id": 3,
        "unit_count": 4,
        "label": "custom",
        "tag_list": [],
        "kids": [],
        "by_name": {},
    }
    assert item == snapshot
    first = call("asdict_shallow", item, omit_defaults=True)
    first.clear()
    assert call("asdict_shallow", item, omit_defaults=True)["item_id"] == 3


def test_frozen_models_and_equality_semantics():
    @dataclasses.dataclass(frozen=True)
    class Pin:
        pin_id: int
        mode: str = "auto"
        limit: typing.Optional[int] = None
        window: tuple = (1, 2)

    pin = Pin(1, mode="".join(["a", "uto"]), window=(1, 2))
    for name in READERS:
        keys = list(call(name, pin, omit_defaults=True))
        assert keys == ["pin_id"], (name, keys)
    assert call("asdict_shallow", Pin(1, "manual", 3, (2, 1)), omit_defaults=True) == {
        "pin_id": 1,
        "mode": "manual",
        "limit": 3,
        "window": (2, 1),
    }


def test_non_models_raise_type_error_with_and_without_the_option():
    Child, Item = models()
    for name in READERS:
        for bad in (Item, Child, dict, 3, object(), {"item_id": 1}):
            for options in ({}, {"omit_defaults": True}, {"omit_defaults": False}):
                try:
                    call(name, bad, **options)
                except TypeError:
                    pass
                else:
                    raise AssertionError(f"{name}({bad!r}, **{options}) did not raise TypeError")


def test_canonical_readers_unchanged_by_default():
    from fieldwire import asdict, asdict_encoded_shallow, asdict_shallow, fields

    Child, Item = models()
    child = Child(1)
    item = Item(2, child=child)
    shallow = asdict_shallow(item)
    assert shallow["child"] is child and list(shallow) == [p for p, _ in NAMES]
    assert list(asdict_encoded_shallow(item)) == [e for _, e in NAMES]
    assert asdict(item)["child"] == {"n": 1, "tag": "t"}
    assert [info.name for info in fields(item)] == [p for p, _ in NAMES]


def main():
    test_every_reader_drops_only_equal_literal_defaults()
    test_required_and_factory_fields_are_never_omitted_and_factories_do_not_run()
    test_shallow_readers_keep_value_identity_and_asdict_filters_each_nested_model()
    test_keys_follow_aliases_and_instances_are_not_mutated()
    test_frozen_models_and_equality_semantics()
    test_non_models_raise_type_error_with_and_without_the_option()
    test_canonical_readers_unchanged_by_default()


if __name__ == "__main__":
    main()
    print("future-1: ok")
