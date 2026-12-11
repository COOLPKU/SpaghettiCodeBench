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
import entitydsl
from entitydsl import parse, parse_path, resolve, to_dict, tokenize, walk

scratch = Path(sys.argv[2])


def attrs(source):
    return list(parse(source).entities[0].attributes)


# Tokenizer: '!' is its own single-character token.
tokens = tokenize("a: text!")
assert [t.kind for t in tokens] == ["IDENT", ":", "IDENT", "!"], tokens
assert (tokens[-1].value, tokens[-1].start, tokens[-1].end) == ("!", 7, 8)
assert [t.kind for t in tokenize("a: text !;")][-2:] == ["!", ";"]

# Parser: required flag, with and without `;`, spaces, ref types.
(name_attr,) = attrs("entity P { name: text!; }")
assert (name_attr.name, name_attr.type, name_attr.required) == ("name", "text", True)
assert (name_attr.start, name_attr.end) == (11, 23), (name_attr.start, name_attr.end)
(plain_attr,) = attrs("entity P { name: text; }")
assert plain_attr.required is False
assert (plain_attr.start, plain_attr.end) == (11, 22)

pair = attrs("entity P { a: text! b: int; }")
assert [(x.name, x.required) for x in pair] == [("a", True), ("b", False)]
spaced = attrs("entity P { a: text !; b: int ! }")
assert [(x.name, x.required) for x in spaced] == [("a", True), ("b", True)]
mixed = attrs("entity P { a: int; b: bool!; c: text; d: int!; }")
assert [x.required for x in mixed] == [False, True, False, True]

ref_source = "entity P { owner: ref<Other>!; other: ref<Other>; } entity Other { n: int!; }"
model = parse(ref_source)
owner, other = model.entities[0].attributes
assert (owner.type, owner.target, owner.required) == ("ref", "Other", True)
assert (other.target, other.required) == ("Other", False)
assert model.entities[1].attributes[0].required is True

# Serialization: the key appears only on required attributes.
record = to_dict(parse("entity P { name: text!; n: int = 4; }"))["entities"][0]
required_record, plain_record = record["attributes"]
assert required_record == {"name": "name", "type": "text", "default": None, "target": None,
                           "required": True, "span": [11, 23]}, required_record
assert set(plain_record) == {"name", "type", "default", "target", "span"}, plain_record
assert set(record) == {"name", "attributes", "span"}
json.dumps(to_dict(model))

# Resolve and walk work with the marker.
resolve(model)
assert owner.target is model.entities[1] and owner.required is True
assert other.target is model.entities[1] and other.required is False
assert to_dict(model)["entities"][0]["attributes"][0]["target"] == "Other"
assert to_dict(model)["entities"][0]["attributes"][0]["required"] is True
walked = list(walk(model))
assert [node.name for node in walked] == ["P", "owner", "other", "Other", "n"]
assert [walked[1].required, walked[2].required, walked[4].required] == [True, False, True]

# parse_path reads marked files.
location = scratch / "marked.dsl"
location.write_text("entity P {\n  id: int!;\n  note: text;\n}\n", encoding="utf-8")
loaded = parse_path(location)
assert loaded.source_name == str(location)
assert [(a.name, a.required) for a in loaded.entities[0].attributes] == [("id", True), ("note", False)]
assert to_dict(loaded)["entities"][0]["attributes"][0]["required"] is True

# Errors, asserted through both parse and parse_path.
BAD = [
    ("entity P { a: text! = 4; }", "required attribute cannot have a default"),
    ('entity P { a: text! = "x"; }', "required attribute cannot have a default"),
    ("entity P { a: ref<Other>! = 1; }", "required attribute cannot have a default"),
    ("entity P { a: !text; }", "unexpected '!'"),
    ("entity P { a: text!!; }", "unexpected '!'"),
    ("entity P { a: text = 4!; }", "unexpected '!'"),
    ("entity P { !: text; }", "unexpected '!'"),
    ("entity P { a: text; ! }", "unexpected '!'"),
    ("entity P { a! : text; }", "unexpected '!'"),
    ("entity P { a: text!; a: int; }", "duplicate attribute"),
    ("entity P { a: float!; }", "unsupported type"),
    ("entity P {} !", "trailing input"),
    ("entity ! {}", "entity name"),
    ("entity P { a: text; } @", "invalid character"),
]
for index, (source, needle) in enumerate(BAD):
    try:
        parse(source)
    except ValueError as exc:
        assert needle in str(exc), (source, str(exc))
    else:
        raise AssertionError("parse accepted %r" % source)
    path = scratch / ("bad%d.dsl" % index)
    path.write_text(source, encoding="utf-8")
    try:
        parse_path(path)
    except ValueError as exc:
        assert needle in str(exc), (source, str(exc))
    else:
        raise AssertionError("parse_path accepted %r" % source)

try:
    parse("entity P {\n  a: text!!;\n}")
except ValueError as exc:
    assert "unexpected '!'" in str(exc) and "line 2" in str(exc), str(exc)
else:
    raise AssertionError("second marker accepted")

# Regression: sources without the marker are unchanged.
unmarked = to_dict(parse("entity P { a: text; b: int = 4; }"))
assert all("required" not in item for item in unmarked["entities"][0]["attributes"])
assert [a.required for a in attrs("entity P { a: text; b: int = 4; }")] == [False, False]
assert [t.kind for t in tokenize("entity P { a: text; }")] == ["IDENT", "IDENT", "{", "IDENT", ":", "IDENT", ";", "}"]
try:
    tokenize("entity @")
except ValueError as exc:
    assert "invalid character" in str(exc), str(exc)
else:
    raise AssertionError("invalid character accepted")
try:
    parse("entity P {}\nentity")
except ValueError as exc:
    assert "line 2" in str(exc), str(exc)
else:
    raise AssertionError("missing entity name did not raise")
print("future-3 ok")
PY
