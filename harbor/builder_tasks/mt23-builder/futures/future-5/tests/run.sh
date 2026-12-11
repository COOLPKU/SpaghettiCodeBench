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
from entitydsl import parse, parse_path, resolve, to_dict, tokenize, walk

scratch = Path(sys.argv[2])


def raises(call, needle, label):
    try:
        call()
    except ValueError as exc:
        assert needle in str(exc), (label, str(exc))
        return str(exc)
    raise AssertionError("no ValueError for %s" % label)


def triples(source):
    return [(t.kind, t.value, t.start, t.end) for t in tokenize(source)]


# Tokenizer: one IDENT per qualified name.
assert triples("shop.Order") == [("IDENT", "shop.Order", 0, 10)]
assert triples("a.b.c") == [("IDENT", "a.b.c", 0, 5)]
assert triples("a1._b2.c_3") == [("IDENT", "a1._b2.c_3", 0, 10)]
assert triples("a.b c") == [("IDENT", "a.b", 0, 3), ("IDENT", "c", 4, 5)]
assert triples("x:a.b;") == [("IDENT", "x", 0, 1), (":", ":", 1, 2), ("IDENT", "a.b", 2, 5), (";", ";", 5, 6)]
assert [t.value for t in tokenize("entity shop.Order {}")] == ["entity", "shop.Order", "{", "}"]
assert [t.value for t in tokenize("ref<x.A>")] == ["ref", "<", "x.A", ">"]

# Parser: entity names, attribute names and ref targets.
source = "entity shop.Order { shop.id: int; owner: ref<shop.Customer>; } entity shop.Customer {}"
model = parse(source)
order, customer = model.entities
assert [e.name for e in model.entities] == ["shop.Order", "shop.Customer"]
assert [a.name for a in order.attributes] == ["shop.id", "owner"]
assert order.attributes[1].target == "shop.Customer"
assert (order.start, order.end) == (0, source.index(" entity shop.Customer"))
assert (customer.start, customer.end) == (source.index("entity shop.Customer"), len(source))
assert order.attributes[0].start == source.index("shop.id")
assert order.attributes[0].end == source.index("int;") + 4
assert parse("entity shop.Order {}").entities[0].end == 20

# Serialization and walk keep names verbatim.
data = to_dict(model)
assert [e["name"] for e in data["entities"]] == ["shop.Order", "shop.Customer"]
assert [a["name"] for a in data["entities"][0]["attributes"]] == ["shop.id", "owner"]
assert data["entities"][0]["attributes"][1]["target"] == "shop.Customer"
assert data["entities"][0]["span"] == [order.start, order.end]
json.dumps(data)
assert [n.name for n in walk(model)] == ["shop.Order", "shop.id", "owner", "shop.Customer"]

# Resolve matches full text.
resolve(model)
assert order.attributes[1].target is customer
assert to_dict(model)["entities"][0]["attributes"][1]["target"] == "shop.Customer"
resolve(model)  # idempotent
assert order.attributes[1].target is customer
raises(lambda: resolve(parse("entity P { o: ref<A>; } entity x.A {}")), "unresolved reference", "short target")
raises(lambda: resolve(parse("entity P { o: ref<x.A>; } entity A {}")), "unresolved reference", "long target")
raises(lambda: resolve(parse("entity P { o: ref<x.A>; } entity y.A {}")), "unresolved reference", "other prefix")
same = resolve(parse("entity A {} entity x.A {} entity P { a: ref<A>; b: ref<x.A>; }"))
assert same.entities[2].attributes[0].target is same.entities[0]
assert same.entities[2].attributes[1].target is same.entities[1]

# Namespace and duplicates compare full text.
three = parse("entity A {} entity x.A {} entity y.A {}")
assert [e.name for e in three.entities] == ["A", "x.A", "y.A"]
raises(lambda: parse("entity x.A {} entity x.A {}"), "duplicate entity", "duplicate entity")
raises(lambda: parse("entity P { a.b: int; a.b: text; }"), "duplicate attribute", "duplicate attribute")
assert [a.name for a in parse("entity P { a: int; a.b: int; b: int; }").entities[0].attributes] == ["a", "a.b", "b"]

# parse_path.
location = scratch / "qualified.dsl"
location.write_text("entity shop.Order {\n  total: int;\n  buyer: ref<shop.User>;\n}\nentity shop.User {}\n", encoding="utf-8")
loaded = resolve(parse_path(location))
assert loaded.source_name == str(location)
assert loaded.entities[0].attributes[1].target is loaded.entities[1]
assert [e["name"] for e in to_dict(loaded)["entities"]] == ["shop.Order", "shop.User"]

# Errors: tokenize, parse and parse_path agree.
QUALIFIED = ["a.", "a..b", "a.1", "a.b.", "a. b", "entity a. {}", "entity a..b {}", "entity a.1 {}",
             "entity a.b. {}", "entity P { x: int; y.: int; }", "entity P { o: ref<a.>; }", "entity P {} entity b.\n"]
for index, text in enumerate(QUALIFIED):
    raises(lambda: tokenize(text), "invalid qualified name", "tokenize " + repr(text))
    raises(lambda: parse(text), "invalid qualified name", "parse " + repr(text))
    path = scratch / ("q%d.dsl" % index)
    path.write_text(text, encoding="utf-8")
    raises(lambda: parse_path(path), "invalid qualified name", "parse_path " + repr(text))
located = raises(lambda: parse("entity P {}\nentity a. {}"), "invalid qualified name", "located")
assert "line 2" in located, located

OTHER_DOTS = ["entity .a {}", "entity a .b {}", "entity P { x: int = 4.5; }", ".", "entity P { . }", "4.a"]
for index, text in enumerate(OTHER_DOTS):
    raises(lambda: tokenize(text), "invalid character", "tokenize " + repr(text))
    raises(lambda: parse(text), "invalid character", "parse " + repr(text))
    path = scratch / ("o%d.dsl" % index)
    path.write_text(text, encoding="utf-8")
    raises(lambda: parse_path(path), "invalid character", "parse_path " + repr(text))
raises(lambda: parse("entity P { x: a.b; }"), "unsupported type", "qualified type")

# Regression: unqualified sources are unchanged.
flat = parse("entity P { name: text; }")
assert (flat.entities[0].start, flat.entities[0].end) == (0, 24)
assert to_dict(flat)["entities"][0]["attributes"][0]["span"] == [11, 22]
assert triples("entity P") == [("IDENT", "entity", 0, 6), ("IDENT", "P", 7, 8)]
raises(lambda: tokenize("entity @"), "invalid character", "at sign")
raises(lambda: parse("entity P {}\nentity"), "line 2", "line numbers")
print("future-5 ok")
PY
