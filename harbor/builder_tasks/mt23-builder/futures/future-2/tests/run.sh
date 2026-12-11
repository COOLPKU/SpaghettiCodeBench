#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
"${PYTHON:-python3}" - "$PWD" <<'PY'
import sys

sys.path.insert(0, sys.argv[1])
from entitydsl import parse, to_dict


def without_spans(value):
    if isinstance(value, dict):
        return {key: without_spans(item) for key, item in value.items() if key != "span"}
    if isinstance(value, list):
        return [without_spans(item) for item in value]
    return value


alias = parse("alias P { name: text; }")
entity = parse("entity P { name: text; }")
assert without_spans(to_dict(alias)) == without_spans(to_dict(entity))
assert [item.name for item in alias.entities] == ["P"]
assert alias.entities[0].attributes[0].name == "name"
assert alias.entities[0].attributes[0].type == "text"

plain = parse("alias P {}")
assert [item.name for item in plain.entities] == ["P"]
assert plain.entities[0].attributes == []
assert (plain.entities[0].start, plain.entities[0].end) == (0, 10)

multi = parse("alias A {} alias B { x: int; }")
assert [item.name for item in multi.entities] == ["A", "B"]
assert multi.entities[1].attributes[0].type == "int"

valued = parse('alias P { name: text = "Ada"; }')
assert valued.entities[0].attributes[0].default == "Ada"

# Boundaries and errors.
try:
    parse("entity P {} alias P {}")
except ValueError as exc:
    assert "duplicate entity" in str(exc), str(exc)
else:
    raise AssertionError("alias did not share the entity namespace")

for bad, needle in (("alias {}", "entity name"), ("alias", "entity name"), ("alias P {} junk", "trailing input"), ("Alias P {}", "trailing input")):
    try:
        parse(bad)
    except ValueError as exc:
        assert needle in str(exc), (bad, str(exc))
    else:
        raise AssertionError("accepted %r" % bad)

# Regression: the entity spelling still records its own offsets.
base = parse("entity P {}")
assert (base.entities[0].start, base.entities[0].end) == (0, 11)
print("future-2 ok")
PY
