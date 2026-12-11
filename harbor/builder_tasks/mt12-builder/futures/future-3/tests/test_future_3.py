"""Future 3: encoded=True addresses field_paths, get_path and replace_path by encoded names."""

import dataclasses
import typing

import fieldwire


def require(name):
    try:
        return getattr(fieldwire, name)
    except AttributeError:
        raise AssertionError(f"fieldwire.{name} is missing") from None


def call(name, *args, **options):
    function = require(name)
    try:
        return function(*args, **options)
    except TypeError as exc:
        if options.get("encoded") and "encoded" in str(exc) and "unexpected keyword" in str(exc):
            raise AssertionError(
                f"fieldwire.{name} does not accept encoded=: the future capability is not implemented"
            ) from None
        raise


def models():
    @dataclasses.dataclass(frozen=True)
    class Geo:
        lat_deg: float = dataclasses.field(metadata={"encode_name": "latitude"})
        lon_deg: float = 0.0

    @fieldwire.wire(rename="kebab")
    @dataclasses.dataclass(frozen=True)
    class Address:
        street_name: str
        geo_point: Geo
        zip_code: str = dataclasses.field(default="", metadata={"encode_name": "zip"})

    @fieldwire.wire(rename="camel")
    @dataclasses.dataclass(frozen=True)
    class Person:
        person_id: int
        home_address: Address
        tags: list
        nick_name: str = ""

    @fieldwire.wire(rename="camel")
    @dataclasses.dataclass
    class Node:
        node_id: int
        parent_node: typing.Optional[object] = None
        side_note: str = ""

    dataclasses.fields(Node)[1].type = Node
    return Geo, Address, Person, Node


# (python path, encoded path) for every leaf of Person, in declaration order.
PERSON_LEAVES = (
    ("person_id", "personId"),
    ("home_address.street_name", "homeAddress.street-name"),
    ("home_address.geo_point.lat_deg", "homeAddress.geo-point.latitude"),
    ("home_address.geo_point.lon_deg", "homeAddress.geo-point.lon_deg"),
    ("home_address.zip_code", "homeAddress.zip"),
    ("tags", "tags"),
    ("nick_name", "nickName"),
)
# Non-leaf and mixed paths: (python path, encoded path)
PERSON_INNER = (
    ("home_address", "homeAddress"),
    ("home_address.geo_point", "homeAddress.geo-point"),
)


def person(models_):
    Geo, Address, Person, Node = models_
    tags = ["a", "b"]
    return Person(1, Address("main", Geo(1.5, 2.5), "z1"), tags, "nick")


def test_field_paths_are_the_encoded_image_of_the_python_paths():
    m = models()
    Geo, Address, Person, Node = m
    py = call("field_paths", Person)
    enc = call("field_paths", Person, encoded=True)
    assert py == tuple(p for p, _ in PERSON_LEAVES), py
    assert enc == tuple(e for _, e in PERSON_LEAVES), enc
    assert call("field_paths", Person, encoded=False) == py
    assert call("field_paths", Address, encoded=True) == ("street-name", "geo-point.latitude", "geo-point.lon_deg", "zip")
    assert call("field_paths", Geo, encoded=True) == ("latitude", "lon_deg")
    # cyclic annotations stay leaves in both name domains
    assert call("field_paths", Node) == ("node_id", "parent_node", "side_note")
    assert call("field_paths", Node, encoded=True) == ("nodeId", "parentNode", "sideNote")
    # every encoded leaf resolves, and to the same object as its python twin
    instance = person(m)
    for py_path, enc_path in zip(py, enc):
        assert call("get_path", instance, enc_path, encoded=True) is call("get_path", instance, py_path)


def test_get_path_reads_by_encoded_segments_with_identity():
    m = models()
    instance = person(m)
    for py_path, enc_path in PERSON_LEAVES + PERSON_INNER:
        expected = call("get_path", instance, py_path)
        assert call("get_path", instance, enc_path, encoded=True) is expected, enc_path
        assert call("get_path", instance, py_path, encoded=False) is expected
    assert call("get_path", instance, "tags", encoded=True) is instance.tags
    assert call("get_path", instance, "homeAddress.geo-point", encoded=True) is instance.home_address.geo_point


def test_replace_path_rebuilds_by_encoded_segments():
    m = models()
    Geo, Address, Person, Node = m
    instance = person(m)
    sentinel = object()
    for py_path, enc_path in PERSON_LEAVES + PERSON_INNER:
        expected = call("replace_path", instance, py_path, sentinel)
        replaced = call("replace_path", instance, enc_path, sentinel, encoded=True)
        assert call("get_path", replaced, py_path) is sentinel, enc_path
        assert replaced == expected, enc_path
        assert replaced is not instance
    assert instance == person(m) and instance.home_address.zip_code == "z1"

    updated = call("replace_path", instance, "homeAddress.geo-point.latitude", 9.0, encoded=True)
    assert updated.home_address.geo_point == Geo(9.0, 2.5)
    assert updated.home_address.street_name == "main" and updated.tags is instance.tags
    assert updated.home_address is not instance.home_address
    assert instance.home_address.geo_point == Geo(1.5, 2.5)
    touched_sibling = call("replace_path", instance, "nickName", "zed", encoded=True)
    assert touched_sibling.home_address is instance.home_address and touched_sibling.nick_name == "zed"


def test_name_domains_are_exclusive_where_they_differ():
    m = models()
    instance = person(m)
    differing = [
        (py, enc) for py, enc in PERSON_LEAVES + PERSON_INNER if py != enc
    ]
    assert len(differing) == 8
    for py_path, enc_path in differing:
        for expect_domain, accepted, rejected in (
            (True, enc_path, py_path),
            (False, py_path, enc_path),
        ):
            call("get_path", instance, accepted, encoded=expect_domain)
            for action in (
                lambda: call("get_path", instance, rejected, encoded=expect_domain),
                lambda: call("replace_path", instance, rejected, 0, encoded=expect_domain),
            ):
                try:
                    action()
                except KeyError:
                    pass
                else:
                    raise AssertionError(f"{rejected!r} accepted in encoded={expect_domain}")
    # a name that is identical in both domains works in both
    assert call("get_path", instance, "tags", encoded=True) is call("get_path", instance, "tags", encoded=False)
    assert call("get_path", instance, "homeAddress.geo-point.lon_deg", encoded=True) == 2.5



def test_error_classes_hold_in_both_modes_for_all_three_operations():
    m = models()
    instance = person(m)
    for encoded, scalar, unknown in (
        (False, "person_id.x", "home_address.nope"),
        (True, "personId.x", "homeAddress.nope"),
    ):
        reads = (
            lambda path: call("get_path", instance, path, encoded=encoded),
            lambda path: call("replace_path", instance, path, 1, encoded=encoded),
        )
        for run in reads:
            for bad_path, error in (
                (unknown, KeyError),
                (scalar, TypeError),
                (3, TypeError),
                (None, TypeError),
                ("", ValueError),
                (".", ValueError),
                ("a..b", ValueError),
                (".a", ValueError),
                ("a.", ValueError),
            ):
                try:
                    run(bad_path)
                except error:
                    pass
                else:
                    raise AssertionError(f"{bad_path!r} encoded={encoded} did not raise {error.__name__}")
        for not_a_model in (3, object(), {"person_id": 1}, type(instance)):
            for name in ("get_path",):
                try:
                    call(name, not_a_model, "person_id", encoded=encoded)
                except TypeError:
                    pass
                else:
                    raise AssertionError(f"{name}({not_a_model!r}) did not raise TypeError")
            try:
                call("replace_path", not_a_model, "person_id", 1, encoded=encoded)
            except TypeError:
                pass
            else:
                raise AssertionError("replace_path accepted a non-instance")
        for bad in (dict, 3, object()):
            try:
                call("field_paths", bad, encoded=encoded)
            except TypeError:
                pass
            else:
                raise AssertionError(f"field_paths({bad!r}) did not raise TypeError")


def test_default_mode_and_replace_fields_are_unchanged():
    m = models()
    Geo, Address, Person, Node = m
    instance = person(m)
    assert call("get_path", instance, "home_address.geo_point.lat_deg") == 1.5
    assert call("replace_path", instance, "nick_name", "q").nick_name == "q"
    assert fieldwire.replace_fields(instance, nick_name="r").nick_name == "r"
    try:
        fieldwire.replace_fields(instance, nickName="r")
    except KeyError:
        pass
    else:
        raise AssertionError("replace_fields must keep addressing Python names")
    assert fieldwire.asdict_encoded_shallow(instance)["homeAddress"] is instance.home_address


def main():
    test_field_paths_are_the_encoded_image_of_the_python_paths()
    test_get_path_reads_by_encoded_segments_with_identity()
    test_replace_path_rebuilds_by_encoded_segments()
    test_name_domains_are_exclusive_where_they_differ()
    test_error_classes_hold_in_both_modes_for_all_three_operations()
    test_default_mode_and_replace_fields_are_unchanged()


if __name__ == "__main__":
    main()
    print("future-3: ok")
