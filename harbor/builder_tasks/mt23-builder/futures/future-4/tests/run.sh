#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
TMPDIR_PATH="$(mktemp -d)"
trap 'rm -rf "$TMPDIR_PATH"' EXIT
"${PYTHON:-python3}" - "$PWD" "$TMPDIR_PATH" <<'PY'
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from entitydsl import parse, parse_path, resolve, to_dict, walk

scratch = Path(sys.argv[2])


def raises(call, needle, label):
    try:
        call()
    except ValueError as exc:
        assert needle in str(exc), (label, str(exc))
        return str(exc)
    raise AssertionError("no ValueError for %s" % label)


# Parse: the clause stores the parent name; entities without it have no parent.
source = "entity A {} entity B extends A { x: int; }"
model = parse(source)
a, b = model.entities
assert [e.name for e in model.entities] == ["A", "B"]
assert a.parent is None and b.parent == "A"
assert [x.name for x in b.attributes] == ["x"] and a.attributes == []
assert (b.start, b.end) == (source.index("entity B"), len(source)), (b.start, b.end)
assert (b.attributes[0].start, b.attributes[0].end) == (source.index("x:"), source.index(";") + 1)
assert (a.start, a.end) == (0, 11)

# Serialization before resolve.
before = to_dict(model)
assert before["entities"][1]["extends"] == "A"
assert set(before["entities"][0]) == {"name", "attributes", "span"}
assert set(before["entities"][1]) == {"name", "attributes", "span", "extends"}
assert before["entities"][1]["span"] == [b.start, b.end]
assert set(before["entities"][1]["attributes"][0]) == {"name", "type", "default", "target", "span"}
json.dumps(before)

# Resolve binds the parent; ref targets keep working in the same pass.
resolve(model)
assert b.parent is a and a.parent is None
resolve(model)  # idempotent
assert b.parent is a
assert to_dict(model) == before
assert [n.name for n in walk(model)] == ["A", "B", "x"]

forward = parse("entity B extends A {} entity A {}")
assert forward.entities[0].parent == "A"
resolve(forward)
assert forward.entities[0].parent is forward.entities[1]
assert to_dict(forward)["entities"][0]["extends"] == "A"

chain = parse("entity C extends B {} entity B extends A {} entity A {}")
resolve(chain)
c, b2, a2 = chain.entities
assert c.parent is b2 and b2.parent is a2 and a2.parent is None
assert [e["extends"] for e in to_dict(chain)["entities"][:2]] == ["B", "A"]

siblings = parse("entity A {} entity B extends A {} entity C extends A {}")
resolve(siblings)
assert siblings.entities[1].parent is siblings.entities[0] is siblings.entities[2].parent

mixed_source = "entity A { b: ref<B>; } entity B extends A { a: ref<A>; }"
mixed = resolve(parse(mixed_source))
ma, mb = mixed.entities
assert ma.attributes[0].target is mb and mb.attributes[0].target is ma and mb.parent is ma
assert [n.name for n in walk(mixed)] == ["A", "b", "B", "a"]
assert to_dict(mixed)["entities"][1]["attributes"][0]["target"] == "A"

# A declaration without a body is still a declaration (round 15).
for text in ("entity B extends A {} entity A", "entity A {} entity B extends A"):
    other = resolve(parse(text))
    names = {e.name: e for e in other.entities}
    assert names["B"].parent is names["A"], text

# parse_path reads files that use the clause.
location = scratch / "child.dsl"
location.write_text("entity Base {\n  id: int;\n}\nentity Child extends Base {\n  note: text;\n}\n", encoding="utf-8")
loaded = resolve(parse_path(location))
assert loaded.source_name == str(location)
assert loaded.entities[1].parent is loaded.entities[0]
assert to_dict(loaded)["entities"][1]["extends"] == "Base"
assert [x.name for x in loaded.entities[1].attributes] == ["note"]

# Parse errors, through parse and parse_path.
PARSE_ERRORS = [
    ("entity B extends {}", "parent name"),
    ("entity B extends", "parent name"),
    ("entity B extends 5 {}", "parent name"),
    ("entity B extends : {}", "parent name"),
    ("entity A {} entity A extends A {}", "duplicate entity"),
    ("entity A {} junk", "trailing input"),
    ("entity {}", "entity name"),
]
for index, (text, needle) in enumerate(PARSE_ERRORS):
    raises(lambda: parse(text), needle, text)
    path = scratch / ("bad%d.dsl" % index)
    path.write_text(text, encoding="utf-8")
    raises(lambda: parse_path(path), needle, text)
message = raises(lambda: parse("entity A {}\nentity B extends {}"), "parent name", "located")
assert "line 2" in message, message

# Resolve errors, repeated resolves keep failing.
RESOLVE_ERRORS = [
    ("entity B extends Missing {}", "unresolved reference"),
    ("entity A {} entity B extends a {}", "unresolved reference"),
    ("entity B extends A {}", "unresolved reference"),
    ("entity A { o: ref<Nope>; } entity B extends A {}", "unresolved reference"),
    ("entity A extends A {}", "circular"),
    ("entity A extends B {} entity B extends A {}", "circular"),
    ("entity A extends B {} entity B extends C {} entity C extends A {}", "circular"),
    ("entity X {} entity A extends B {} entity B extends A {}", "circular"),
    ("entity A extends A {} entity B extends A {}", "circular"),
]
for text, needle in RESOLVE_ERRORS:
    broken = parse(text)
    raises(lambda: resolve(broken), needle, text)
    raises(lambda: resolve(broken), needle, text + " (again)")

# Regression: plain models are unaffected.
plain = parse("entity P { owner: ref<Other>; } entity Other {}")
assert all(e.parent is None for e in plain.entities)
resolve(plain)
assert plain.entities[0].attributes[0].target is plain.entities[1]
assert all("extends" not in record for record in to_dict(plain)["entities"])
assert to_dict(plain)["entities"][0]["span"] == [0, len("entity P { owner: ref<Other>; }")]
raises(lambda: resolve(parse("entity P { owner: ref<Other>; }")), "unresolved reference", "plain unresolved")
raises(lambda: parse("entity P {}\nentity"), "line 2", "line numbers")
named = parse("entity P {}", source_name="x.dsl")
assert named.source_name == "x.dsl"
print("future-4 ok")
PY
