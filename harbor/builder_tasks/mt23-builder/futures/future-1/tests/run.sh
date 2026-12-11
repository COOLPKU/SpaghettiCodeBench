#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
"${PYTHON:-python3}" - "$PWD" <<'PY'
import copy
import json
import sys

sys.path.insert(0, sys.argv[1])
import entitydsl

assert hasattr(entitydsl, "from_dict"), "entitydsl.from_dict is missing"
from_dict = entitydsl.from_dict
parse = entitydsl.parse
to_dict = entitydsl.to_dict
resolve = entitydsl.resolve
walk = entitydsl.walk

SOURCES = [
    "",
    "entity P {}",
    "entity P { name: text; }",
    'entity P { name: text = "Ada"; age: int = 4; active: bool = false; on: bool = true; }',
    'entity P { quote: text = "a\\"b"; }',
    "entity P { owner: ref<Other>; } entity Other { n: int; }",
    "entity A {}\r\nentity B { x: text; }",
    "# note\nentity Q {}\n\nentity R { a: int = 0; b: text; }",
]

# Round trip through every published entry point of the model.
for source in SOURCES:
    parsed = parse(source, source_name="s.dsl")
    data = to_dict(parsed)
    frozen = copy.deepcopy(data)
    rebuilt = from_dict(data)
    assert data == frozen, "from_dict mutated its input for %r" % source
    assert type(rebuilt) is type(parsed), source
    assert rebuilt.source_name == "s.dsl"
    assert to_dict(rebuilt) == data, source
    assert [type(n) for n in walk(rebuilt)] == [type(n) for n in walk(parsed)], source
    assert [n.name for n in walk(rebuilt)] == [n.name for n in walk(parsed)], source
    for old, new in zip(parsed.entities, rebuilt.entities):
        assert type(new) is type(old)
        assert (new.start, new.end) == (old.start, old.end), source
        for old_attr, new_attr in zip(old.attributes, new.attributes):
            assert type(new_attr) is type(old_attr)
            assert (new_attr.start, new_attr.end) == (old_attr.start, old_attr.end), source
            assert new_attr.default == old_attr.default and type(new_attr.default) is type(old_attr.default), source
            assert new_attr.target == old_attr.target, source
    via_json = from_dict(json.loads(json.dumps(data)))
    assert to_dict(via_json) == data, source
    # Independence: editing the input data afterwards must not reach the model.
    for record in data["entities"]:
        record["name"] = "Changed"
        record["span"] = [99, 99]
        record["attributes"].append({"name": "late", "type": "int"})
        for item in record["attributes"]:
            item["name"] = "Changed"
    data["entities"].append({"name": "Late"})
    data["source_name"] = "changed"
    assert to_dict(rebuilt) == frozen, "rebuilt model shares containers with its input"

# Booleans stay booleans, defaults keep their types.
typed = from_dict(to_dict(parse("entity P { a: bool = false; b: int = 0; c: text = \"\"; }")))
defaults = [attr.default for attr in typed.entities[0].attributes]
assert defaults == [False, 0, ""] and [type(v) for v in defaults] == [bool, int, str], defaults

# References stay names until resolve binds them to the rebuilt entities.
ref_source = "entity P { owner: ref<Other>; } entity Other {}"
rebuilt = from_dict(to_dict(parse(ref_source)))
assert rebuilt.entities[0].attributes[0].target == "Other"
resolve(rebuilt)
assert rebuilt.entities[0].attributes[0].target is rebuilt.entities[1]
assert to_dict(rebuilt) == to_dict(resolve(parse(ref_source)))
resolve(rebuilt)  # idempotent
assert rebuilt.entities[0].attributes[0].target is rebuilt.entities[1]
dangling = from_dict(to_dict(parse("entity P { owner: ref<Missing>; }")))
try:
    resolve(dangling)
except ValueError as exc:
    assert "unresolved reference" in str(exc), str(exc)
else:
    raise AssertionError("resolve accepted a dangling target on a rebuilt model")

# A model that was resolved before serialization rebuilds the same way.
resolved_data = to_dict(resolve(parse(ref_source)))
assert resolved_data["entities"][0]["attributes"][0]["target"] == "Other"
assert to_dict(from_dict(resolved_data)) == resolved_data

# Omitted keys.
bare = from_dict({})
assert bare.entities == [] and bare.source_name == "<string>"
sparse = from_dict({"source_name": "x", "entities": [
    {"name": "P"},
    {"name": "Q", "attributes": [{"name": "a", "type": "text"}, {"name": "o", "type": "ref", "target": "P"}]},
]})
assert sparse.source_name == "x"
assert [e.name for e in sparse.entities] == ["P", "Q"]
assert sparse.entities[0].attributes == []
assert (sparse.entities[0].start, sparse.entities[0].end) == (0, 0)
first = sparse.entities[1].attributes[0]
assert (first.name, first.type, first.default, first.target) == ("a", "text", None, None)
assert (first.start, first.end) == (0, 0)
assert sparse.entities[1].attributes[1].target == "P"

# Errors: the same rule must hold for source text and for dictionaries.
def attr(name="a", type_="text", **extra):
    record = {"name": name, "type": type_}
    record.update(extra)
    return record


def one(*attrs, name="P"):
    return {"name": name, "attributes": list(attrs)}


RULES = [
    ("entity P {} entity P {}", {"entities": [one(), one()]}, "duplicate entity"),
    ("entity P { x: text; x: int; }", {"entities": [one(attr("x"), attr("x", "int"))]}, "duplicate attribute"),
    ("entity P { x: float; }", {"entities": [one(attr("x", "float"))]}, "unsupported type"),
    ("entity {}", {"entities": [{"attributes": []}]}, "entity name"),
]
for source, data, needle in RULES:
    try:
        parse(source)
    except ValueError as exc:
        assert needle in str(exc), (source, str(exc))
    else:
        raise AssertionError("parse accepted %r" % source)
    frozen = copy.deepcopy(data)
    try:
        from_dict(data)
    except ValueError as exc:
        assert needle in str(exc), (data, str(exc))
    else:
        raise AssertionError("from_dict accepted %r" % (data,))
    assert data == frozen

VALUE_ERRORS = [
    ({"entities": [one(name="")]}, "entity name"),
    ({"entities": [one(name=7)]}, "entity name"),
    ({"entities": [one(name=None)]}, "entity name"),
    ({"entities": [{"name": "P", "attributes": [{"type": "text"}]}]}, "attribute name"),
    ({"entities": [one(attr(""))]}, "attribute name"),
    ({"entities": [one(attr(5))]}, "attribute name"),
    ({"entities": [{"name": "P", "attributes": [{"name": "a"}]}]}, "unsupported type"),
    ({"entities": [one(attr("a", None))]}, "unsupported type"),
    ({"entities": [one(attr("a", "Text"))]}, "unsupported type"),
    ({"entities": [one(name="A"), one(name="A")]}, "duplicate entity"),
]
for data, needle in VALUE_ERRORS:
    frozen = copy.deepcopy(data)
    try:
        from_dict(data)
    except ValueError as exc:
        assert needle in str(exc), (data, str(exc))
    else:
        raise AssertionError("from_dict accepted %r" % (data,))
    assert data == frozen, "failing from_dict mutated %r" % (data,)

TYPE_ERRORS = [[], None, "entity P {}", 3, (("entities", []),),
               {"entities": [None]}, {"entities": ["P"]},
               {"entities": [{"name": "P", "attributes": [None]}]},
               {"entities": [{"name": "P", "attributes": ["a"]}]}]
for data in TYPE_ERRORS:
    try:
        from_dict(data)
    except TypeError:
        pass
    else:
        raise AssertionError("from_dict accepted %r" % (data,))

# Regression at the same call sites: published parse/to_dict behavior is intact.
plain = parse("entity P {}")
assert to_dict(plain) == {"source_name": "<string>", "entities": [{"name": "P", "attributes": [], "span": [0, 11]}]}
assert to_dict(parse("entity P { name: text; }"))["entities"][0]["attributes"][0] == {
    "name": "name", "type": "text", "default": None, "target": None, "span": [11, 22]}
assert parse("").entities == []
try:
    parse("entity P {}\nentity")
except ValueError as exc:
    assert "line 2" in str(exc), str(exc)
else:
    raise AssertionError("missing entity name did not raise")
print("future-1 ok")
PY
