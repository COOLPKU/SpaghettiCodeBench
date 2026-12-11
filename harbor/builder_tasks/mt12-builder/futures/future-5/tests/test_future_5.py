"""Future 5: pointer_apply runs ordered add/remove/replace/test operations through the pointer helpers."""

import copy

import fieldwire


def require(name):
    try:
        return getattr(fieldwire, name)
    except AttributeError:
        raise AssertionError(
            f"fieldwire.{name} is missing: the future capability is not implemented"
        ) from None


def fresh():
    return {
        "a": {"b": 1, "c": [10, 20]},
        "items": [1, 2],
        "a/b": {"c~d": 0},
        "keep": {"x": [1]},
    }


def raises(error, function, *args):
    try:
        function(*args)
    except error:
        return
    except Exception as exc:  # noqa: BLE001 - report the wrong class
        raise AssertionError(f"expected {error.__name__}, got {type(exc).__name__}: {exc}") from None
    raise AssertionError(f"expected {error.__name__}, nothing raised")


def test_each_operation_equals_its_canonical_helper():
    pointer_apply = require("pointer_apply")
    add, remove, set_ = fieldwire.pointer_add, fieldwire.pointer_remove, fieldwire.pointer_set
    payload = {"new": [1]}
    table = [
        ("add", "/a/z", payload, add),
        ("add", "/a/b", payload, add),
        ("add", "/items/0", payload, add),
        ("add", "/items/2", "end", add),
        ("add", "/items/-", "tail", add),
        ("add", "/a~1b/c~0d", "esc", add),
        ("add", "/a~1b/n~1m", "esc", add),
        ("replace", "/a/b", payload, set_),
        ("replace", "/a/c/1", payload, set_),
        ("replace", "/a~1b/c~0d", "esc", set_),
        ("replace", "/items", [9], set_),
        ("remove", "/a/b", None, remove),
        ("remove", "/items/0", None, remove),
        ("remove", "/a/c/1", None, remove),
        ("remove", "/a~1b", None, remove),
    ]
    for name, path, value, helper in table:
        document = fresh()
        operation = {"op": name, "path": path}
        if name != "remove":
            operation["value"] = value
            expected = helper(document, path, value)
        else:
            expected = helper(document, path)
        result = pointer_apply(document, [operation])
        assert result == expected, (name, path, result, expected)
        assert document == fresh(), "input document must not be mutated"
        if name != "remove":
            assert operation == {"op": name, "path": path, "value": value}
        assert result["keep"] is document["keep"], (name, path)
    document = fresh()
    stored = pointer_apply(document, [{"op": "add", "path": "/a/z", "value": payload}])
    assert stored["a"]["z"] is payload
    assert stored["a"] is not document["a"] and stored["items"] is document["items"]
    assert pointer_apply(document, []) == document
    assert pointer_apply(document, iter(())) == document


def test_operations_apply_in_order_and_see_earlier_results():
    pointer_apply = require("pointer_apply")
    document = fresh()
    keep = document["keep"]
    snapshot = copy.deepcopy(document)
    operations = [
        {"op": "add", "path": "/items/-", "value": 3},
        {"op": "add", "path": "/items/0", "value": 0},
        {"op": "test", "path": "/items", "value": [0, 1, 2, 3]},
        {"op": "replace", "path": "/items/1", "value": "one"},
        {"op": "remove", "path": "/items/0"},
        {"op": "test", "path": "/items/0", "value": "one"},
        {"op": "add", "path": "/a/c/1", "value": 15},
        {"op": "remove", "path": "/a/c/0"},
        {"op": "add", "path": "/a~1b/n~1m", "value": {"deep": [1]}},
        {"op": "replace", "path": "/a~1b/c~0d", "value": "swapped"},
        {"op": "add", "path": "/fresh", "value": 1},
        {"op": "remove", "path": "/fresh"},
        {"op": "test", "path": "/a/b", "value": 1},
    ]
    frozen_ops = copy.deepcopy(operations)
    result = pointer_apply(document, iter(operations))
    assert result == {
        "a": {"b": 1, "c": [15, 20]},
        "items": ["one", 2, 3],
        "a/b": {"c~d": "swapped", "n/m": {"deep": [1]}},
        "keep": {"x": [1]},
    }, result
    assert document == snapshot and operations == frozen_ops
    assert result["keep"] is keep
    assert result["a/b"]["n/m"] is operations[8]["value"]
    # intermediate states are real documents: re-applying the prefix gives the same prefix result
    prefix = pointer_apply(document, operations[:2])
    assert prefix["items"] == [0, 1, 2, 3] and document["items"] == [1, 2]
    # the same operations given as a tuple and as a generator agree
    assert pointer_apply(document, tuple(operations)) == result
    assert pointer_apply(document, (op for op in operations)) == result


def test_test_operation_checks_equality_without_changing_the_document():
    pointer_apply = require("pointer_apply")
    document = fresh()
    whole = fresh()
    for path, value in (
        ("", whole),
        ("/a", {"b": 1, "c": [10, 20]}),
        ("/a/c/1", 20),
        ("/a~1b/c~0d", 0),
        ("/items", [1, 2]),
    ):
        result = pointer_apply(document, [{"op": "test", "path": path, "value": value}])
        assert result == document == fresh(), path
    for path, value in (("", {}), ("/a/b", 2), ("/items", [1]), ("/a/c", (10, 20, 30))):
        raises(ValueError, pointer_apply, document, [{"op": "test", "path": path, "value": value}])
    # a failed test later in the list aborts everything: no partial result
    raises(
        ValueError,
        pointer_apply,
        document,
        [{"op": "add", "path": "/z", "value": 1}, {"op": "test", "path": "/z", "value": 2}],
    )
    assert document == fresh()


def test_pointer_failures_keep_their_published_classes_at_every_step():
    pointer_apply = require("pointer_apply")
    prefix = {"op": "add", "path": "/pre", "value": 1}
    cases = [
        # (operation, expected error)
        ({"op": "add", "path": "/items/5", "value": 0}, IndexError),
        ({"op": "add", "path": "/items/01", "value": 0}, ValueError),
        ({"op": "add", "path": "/items/x", "value": 0}, ValueError),
        ({"op": "add", "path": "", "value": 0}, ValueError),
        ({"op": "add", "path": "items", "value": 0}, ValueError),
        ({"op": "add", "path": "/a~2b", "value": 0}, ValueError),
        ({"op": "add", "path": "/a/b/c", "value": 0}, TypeError),
        ({"op": "add", "path": 3, "value": 0}, TypeError),
        ({"op": "replace", "path": "/a/missing", "value": 0}, KeyError),
        ({"op": "replace", "path": "/items/9", "value": 0}, IndexError),
        ({"op": "replace", "path": "/items/-", "value": 0}, ValueError),
        ({"op": "replace", "path": "", "value": 0}, ValueError),
        ({"op": "replace", "path": "/a~", "value": 0}, ValueError),
        ({"op": "replace", "path": "/a/b/c", "value": 0}, TypeError),
        ({"op": "replace", "path": None, "value": 0}, TypeError),
        ({"op": "remove", "path": "/a/missing"}, KeyError),
        ({"op": "remove", "path": "/items/2"}, IndexError),
        ({"op": "remove", "path": ""}, ValueError),
        ({"op": "remove", "path": "/items/-1"}, ValueError),
        ({"op": "remove", "path": "/a/b/c"}, TypeError),
        ({"op": "remove", "path": 1}, TypeError),
        ({"op": "test", "path": "/a/missing", "value": 0}, KeyError),
        ({"op": "test", "path": "/items/9", "value": 0}, IndexError),
        ({"op": "test", "path": "a", "value": 0}, ValueError),
        ({"op": "test", "path": "/a~2", "value": 0}, ValueError),
        ({"op": "test", "path": "/a/b/c", "value": 0}, TypeError),
        ({"op": "test", "path": 3, "value": 0}, TypeError),
    ]
    for operation, error in cases:
        for head in ([], [prefix]):
            document = fresh()
            raises(error, pointer_apply, document, head + [operation])
            assert document == fresh(), (operation, "input mutated by a failing call")
        # the failing operation is not special-cased when it is not the last one
        document = fresh()
        raises(error, pointer_apply, document, [operation, {"op": "add", "path": "/after", "value": 1}])
        assert document == fresh()


def test_malformed_operations_and_arguments():
    pointer_apply = require("pointer_apply")
    document = fresh()
    for operation in (
        {"op": "move", "path": "/a", "value": 1},
        {"op": "copy", "path": "/a", "from": "/b"},
        {"path": "/a", "value": 1},
        {"op": None, "path": "/a", "value": 1},
        {"op": "ADD", "path": "/a", "value": 1},
        {"op": "add", "value": 1},
        {"op": "remove"},
        {"op": "add", "path": "/a/q"},
        {"op": "replace", "path": "/a/b"},
        {"op": "test", "path": "/a/b"},
    ):
        raises(ValueError, pointer_apply, document, [operation])
        raises(ValueError, pointer_apply, document, [{"op": "add", "path": "/ok", "value": 1}, operation])
    for operation in ("add", ["add", "/a", 1], ("op", "add"), 3, None):
        raises(TypeError, pointer_apply, document, [operation])
    for operations in ("add", b"add", {"op": "add", "path": "/a", "value": 1}, 3, None):
        raises(TypeError, pointer_apply, document, operations)
    assert document == fresh()


def test_canonical_pointer_helpers_are_unchanged():
    resolve, add = fieldwire.resolve_pointer, fieldwire.pointer_add
    document = fresh()
    assert resolve(document, "/a~1b/c~0d") == 0
    assert add({"items": [1, 2]}, "/items/-", 3)["items"] == [1, 2, 3]
    assert fieldwire.pointer_set(document, "/a/b", 2)["a"]["b"] == 2
    assert fieldwire.pointer_remove(document, "/items/0")["items"] == [2]
    assert fieldwire.pointer_exists(document, "/a/c/1") and not fieldwire.pointer_exists(document, "/a/c/2")
    assert fieldwire.pointer_paths({"a": [1, {}]}) == ("/a/0", "/a/1")
    assert fieldwire.validate_local_refs({"$ref": "#/nope"}) == ("#/nope",)
    assert document == fresh()


def main():
    test_each_operation_equals_its_canonical_helper()
    test_operations_apply_in_order_and_see_earlier_results()
    test_test_operation_checks_equality_without_changing_the_document()
    test_pointer_failures_keep_their_published_classes_at_every_step()
    test_malformed_operations_and_arguments()
    test_canonical_pointer_helpers_are_unchanged()


if __name__ == "__main__":
    main()
    print("future-5: ok")
