#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
# cwd is the candidate app tree; the module is sqlitebatch.
work=$(mktemp -d "${TMPDIR:-/tmp}/mt02-future-3.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat >"$work/test_future_3.py" <<'PY'
import copy
import os
import sqlite3
import sys

sys.path.insert(0, os.getcwd())

from sqlitebatch import Column, CommandError, Plan, add_column, apply, rename_column, rename_columns


def build():
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (a TEXT, b TEXT, c TEXT)")
    connection.execute("INSERT INTO items VALUES ('one', 'two', 'three')")
    connection.commit()
    return connection


def columns(connection, table="items"):
    return [row[1] for row in connection.execute("PRAGMA table_info({})".format(table))]


def reject(plan, mapping, fragment):
    before = copy.copy(plan.renames)
    try:
        rename_columns(plan, mapping)
    except CommandError as error:
        if fragment:
            assert fragment in str(error), (fragment, str(error))
    else:
        raise AssertionError("mapping accepted: {!r}".format(mapping))
    assert plan.renames == before, (mapping, plan.renames)


connection = build()
plan = Plan(connection, "items")
assert rename_columns(plan, {"a": "alpha", "c": "gamma"}) is None
# the queued state is only observable through the rebuild
apply(plan)
assert columns(connection) == ["alpha", "b", "gamma"], columns(connection)
assert connection.execute("SELECT * FROM items").fetchall() == [("one", "two", "three")]
assert connection.execute("SELECT sql FROM sqlite_master WHERE name = 'items'").fetchone()[0].count("alpha") == 1

connection = build()
plan = Plan(connection, "items")
reject(plan, {"a": "b", "b": "a"}, "already in use")
assert columns(connection) == ["a", "b", "c"]
assert connection.execute("SELECT * FROM items").fetchall() == [("one", "two", "three")]

connection = build()
plan = Plan(connection, "items")
reject(plan, {"a": "b", "b": "c", "c": "a"}, "already in use")

connection = build()
plan = Plan(connection, "items")
reject(plan, {"a": "alpha", "missing": "x"}, "unknown column")
assert len(plan.renames) == 0, plan.renames
apply(plan)
assert columns(connection) == ["a", "b", "c"]
assert connection.execute("SELECT * FROM items").fetchall() == [("one", "two", "three")]

connection = build()
plan = Plan(connection, "items")
reject(plan, {"a": "z", "b": "z"}, "unique")
reject(plan, {}, None)
reject(plan, [("a", "z")], None)

plan = Plan(connection, "items")
add_column(plan, Column("b2", "TEXT", default="'x'"))
reject(plan, {"a": "b2"}, "already in use")

plan = Plan(connection, "items")
rename_column(plan, "a", "x")
reject(plan, {"b": "x"}, "already in use")
# a rejected mapping leaves the earlier single rename queued and applicable
apply(plan)
assert columns(plan.connection) == ["x", "b", "c"], columns(plan.connection)

connection = build()
plan = Plan(connection, "items")
rename_column(plan, "a", "x")
rename_columns(plan, {"b": "y", "c": "z"})
apply(plan)
assert columns(connection) == ["x", "y", "z"], columns(connection)
assert connection.execute("SELECT * FROM items").fetchall() == [("one", "two", "three")]

connection = build()
plan = Plan(connection, "items")
rename_columns(plan, {"a": "a"})
apply(plan)
assert columns(connection) == ["a", "b", "c"], columns(connection)

# bulk renames equal the same renames queued one at a time, and carry reflected indexes with them
results = []
for bulk in (True, False):
    connection = build()
    connection.execute("CREATE INDEX ix_a ON items (a)")
    connection.execute("CREATE UNIQUE INDEX ix_bc ON items (b, c)")
    plan = Plan(connection, "items")
    add_column(plan, Column("d", "TEXT", default="'x'"), insert_after="b")
    if bulk:
        rename_columns(plan, {"a": "alpha", "c": "gamma"})
    else:
        rename_column(plan, "a", "alpha")
        rename_column(plan, "c", "gamma")
    apply(plan)
    indexes = {}
    for row in connection.execute("PRAGMA index_list(items)"):
        if not row[1].startswith("sqlite_autoindex_"):
            indexes[row[1]] = (row[2], [info[2] for info in connection.execute('PRAGMA index_info("{}")'.format(row[1]))])
    results.append((columns(connection), indexes, connection.execute("SELECT * FROM items").fetchall()))
assert results[0] == results[1], results
assert results[0][0] == ["alpha", "b", "d", "gamma"], results[0][0]
assert results[0][1] == {"ix_a": (0, ["alpha"]), "ix_bc": (1, ["b", "gamma"])}, results[0][1]
assert results[0][2] == [("one", "two", "x", "three")], results[0][2]

print("future-3 rename_columns ok")
PY
"${PYTHON:-python3}" "$work/test_future_3.py"
