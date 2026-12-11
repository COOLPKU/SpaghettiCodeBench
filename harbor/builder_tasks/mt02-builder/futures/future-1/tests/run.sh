#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
# cwd is the candidate app tree; the module is sqlitebatch.
work=$(mktemp -d "${TMPDIR:-/tmp}/mt02-future-1.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat >"$work/test_future_1.py" <<'PY'
import os
import sqlite3
import sys

sys.path.insert(0, os.getcwd())

from sqlitebatch import Column, CommandError, Plan, add_column, apply, create_index, drop_column, explain


def build(connection):
    connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL, n INTEGER)")
    connection.executemany("INSERT INTO items (id, name, n) VALUES (?, ?, ?)", [(1, "a", 10), (2, "b", 20)])
    connection.commit()


def schema(connection):
    return tuple(connection.execute(
        "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
    ))


def rows(connection):
    return tuple(connection.execute("SELECT id, name, n, score FROM items ORDER BY id"))


def snapshot(connection):
    return schema(connection), tuple(connection.execute("SELECT * FROM items ORDER BY id"))


connection = sqlite3.connect(":memory:")
build(connection)
plan = Plan(connection, "items")
add_column(plan, Column("score", "INTEGER", default="0"), insert_after="n")
create_index(plan, "ix_n", ["n"], unique=True)
before = snapshot(connection)

statements = explain(plan)
assert isinstance(statements, tuple), type(statements)
assert all(isinstance(statement, str) for statement in statements), statements
assert len(statements) == 5, statements
assert snapshot(connection) == before, "explain modified the database"
assert connection.execute(
    "SELECT count(*) FROM sqlite_master WHERE name = ?", (plan.temp_name,)
).fetchone()[0] == 0, "explain created the temporary table"
for statement in statements:
    upper = statement.upper()
    assert "SAVEPOINT" not in upper and "RELEASE" not in upper and "ROLLBACK" not in upper, statement

assert statements[0].startswith("CREATE TABLE "), statements[0]
assert plan.temp_name in statements[0], statements[0]
assert statements[1].startswith("INSERT INTO "), statements[1]
assert plan.temp_name in statements[1] and "SELECT" in statements[1].upper() and "FROM" in statements[1].upper(), statements[1]
assert statements[2].startswith("DROP TABLE") and "items" in statements[2] and plan.temp_name not in statements[2], statements[2]
assert statements[3].startswith("ALTER TABLE") and plan.temp_name in statements[3], statements[3]
assert "RENAME TO" in statements[3].upper() and "items" in statements[3].replace(plan.temp_name, ""), statements[3]
assert statements[4].startswith("CREATE UNIQUE INDEX") and "ix_n" in statements[4] and "items" in statements[4], statements[4]

manual = sqlite3.connect(":memory:")
build(manual)
for statement in statements:
    manual.execute(statement)

reference = sqlite3.connect(":memory:")
build(reference)
reference_plan = Plan(reference, "items")
add_column(reference_plan, Column("score", "INTEGER", default="0"), insert_after="n")
create_index(reference_plan, "ix_n", ["n"], unique=True)
traced = []
reference.set_trace_callback(traced.append)
assert apply(reference_plan) is reference_plan, "apply no longer returns the plan"
reference.set_trace_callback(None)


def normal(text):
    return text.strip().rstrip(";").strip()


executed = tuple(
    normal(text) for text in traced if text.lstrip().upper().startswith(("CREATE", "INSERT", "DROP", "ALTER"))
)
assert executed == tuple(normal(text) for text in statements), (executed, statements)
assert schema(manual) == schema(reference), (schema(manual), schema(reference))
assert list(rows(manual)) == [(1, "a", 10, 0), (2, "b", 20, 0)], rows(manual)
assert list(rows(reference)) == [(1, "a", 10, 0), (2, "b", 20, 0)], rows(reference)
assert manual.execute(
    "SELECT count(*) FROM sqlite_master WHERE name = ?", (plan.temp_name,)
).fetchone()[0] == 0, "manual execution left the temporary table"

bad = sqlite3.connect(":memory:")
build(bad)
bad_plan = Plan(bad, "items")
create_index(bad_plan, "ix_bad", ["missing"])
bad_before = snapshot(bad)
try:
    explain(bad_plan)
except CommandError as error:
    assert "unknown columns" in str(error), str(error)
else:
    raise AssertionError("explain accepted an index over an unknown column")
assert snapshot(bad) == bad_before, "failed explain modified the database"
try:
    apply(bad_plan)
except CommandError:
    pass
else:
    raise AssertionError("apply accepted an index over an unknown column")
assert snapshot(bad) == bad_before, "failed apply modified the database"

checked = sqlite3.connect(":memory:")
checked.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, n INTEGER, CONSTRAINT ck_n CHECK (n > 0))")
checked.execute("INSERT INTO items VALUES (1, 5)")
checked.commit()
checked_plan = Plan(checked, "items")
drop_column(checked_plan, "n")
try:
    explain(checked_plan)
except CommandError as error:
    assert "constraint" in str(error), str(error)
else:
    raise AssertionError("explain accepted dropping a CHECK-referenced column")
assert [row[1] for row in checked.execute("PRAGMA table_info(items)")] == ["id", "n"]
assert checked.execute("SELECT * FROM items").fetchall() == [(1, 5)]

print("future-1 explain ok")
PY
"${PYTHON:-python3}" "$work/test_future_1.py"
