#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
# cwd is the candidate app tree; the module is sqlitebatch.
work=$(mktemp -d "${TMPDIR:-/tmp}/mt02-future-5.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat >"$work/test_future_5.py" <<'PY'
import os
import sqlite3
import sys

sys.path.insert(0, os.getcwd())

from sqlitebatch import (
    Column,
    CommandError,
    Plan,
    add_column,
    apply,
    create_index,
    drop_column,
    rename_column,
    rename_index,
)

LEGACY = "CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, legacy TEXT, n INTEGER)"


def build(ddl=LEGACY, index="CREATE INDEX ix_old ON items (n)", rows=((1, "a", "x", 10), (2, "b", "y", 20))):
    connection = sqlite3.connect(":memory:")
    connection.execute(ddl)
    if index:
        connection.execute(index)
    connection.executemany("INSERT INTO items VALUES ({})".format(", ".join("?" * len(rows[0]))), rows)
    connection.commit()
    return connection


def migrate(connection, idempotent, *extra):
    plan = Plan(connection, "items", idempotent=idempotent)
    rename_column(plan, "name", "label")
    drop_column(plan, "legacy")
    add_column(plan, Column("score", "INTEGER", default="0"), insert_after="n")
    create_index(plan, "ix_label", ["label"], unique=True)
    rename_index(plan, "ix_old", "ix_n")
    for step in extra:
        step(plan)
    return apply(plan)


def snapshot(connection):
    schema = tuple(connection.execute(
        "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
    ))
    return schema, tuple(connection.execute("SELECT * FROM items ORDER BY id"))


def shape(connection, table="items"):
    columns = [tuple(row[1:]) for row in connection.execute("PRAGMA table_info({})".format(table))]
    indexes = {}
    for row in connection.execute("PRAGMA index_list({})".format(table)):
        if row[1].startswith("sqlite_autoindex_"):
            continue
        indexes[row[1]] = (row[2], [info[2] for info in connection.execute('PRAGMA index_info("{}")'.format(row[1]))])
    return columns, indexes, connection.execute("SELECT * FROM {} ORDER BY 1".format(table)).fetchall()


def tables(connection):
    return sorted(row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'"))


def traced(connection, call):
    seen = []
    connection.set_trace_callback(seen.append)
    try:
        result = call()
    finally:
        connection.set_trace_callback(None)
    return result, seen


def writes(statements):
    return [s for s in statements if s.lstrip().upper().startswith(("CREATE", "DROP", "ALTER", "INSERT", "DELETE", "UPDATE"))]


MIGRATED = [
    ("id", "INTEGER", 0, None, 1),
    ("label", "TEXT", 0, None, 0),
    ("n", "INTEGER", 0, None, 0),
    ("score", "INTEGER", 0, "0", 0),
]
INDEXES = {"ix_n": (0, ["n"]), "ix_label": (1, ["label"])}
ROWS = [(1, "a", 10, 0), (2, "b", 20, 0)]

# --- the first run migrates; every re-run executes no DDL/DML and changes nothing -----------------
connection = build()
migrate(connection, True)
columns, indexes, rows = shape(connection)
assert columns == MIGRATED, columns
assert indexes == INDEXES, indexes
assert rows == ROWS, rows
assert tables(connection) == ["items"], tables(connection)

settled = snapshot(connection)
for attempt in range(3):
    _, seen = traced(connection, lambda: migrate(connection, True))
    assert not writes(seen), (attempt, writes(seen))
    assert snapshot(connection) == settled, "re-run changed the database"
    connection.execute("INSERT INTO items (id, label, n) VALUES (?, ?, ?)", (10 + attempt, "r{}".format(attempt), 1))
    connection.commit()
    settled = snapshot(connection)
assert tables(connection) == ["items"], tables(connection)

# --- a half-applied table converges to the same schema and rows -----------------------------------
reference = build()
migrate(reference, False)
partials = [
    ("score added already", "CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, legacy TEXT, n INTEGER, score INTEGER DEFAULT 0)",
     "CREATE INDEX ix_old ON items (n)", ((1, "a", "x", 10, 0), (2, "b", "y", 20, 0))),
    ("renamed and dropped already", "CREATE TABLE items (id INTEGER PRIMARY KEY, label TEXT, n INTEGER)",
     "CREATE INDEX ix_old ON items (n)", ((1, "a", 10), (2, "b", 20))),
    ("index renamed already", LEGACY, "CREATE INDEX ix_n ON items (n)", ((1, "a", "x", 10), (2, "b", "y", 20))),
    ("label index exists", LEGACY, None, ((1, "a", "x", 10), (2, "b", "y", 20))),
]
for label, ddl, index, rows in partials:
    connection = build(ddl, index, rows)
    if label == "label index exists":
        connection.execute("CREATE UNIQUE INDEX ix_label ON items (name)")
        connection.execute("CREATE INDEX ix_old ON items (n)")
    migrate(connection, True)
    got = shape(connection)
    want = shape(reference)
    assert got[0] == want[0], (label, got[0], want[0])
    assert got[1] == want[1], (label, got[1], want[1])
    assert got[2] == want[2], (label, got[2], want[2])
    assert tables(connection) == ["items"], (label, tables(connection))
    _, seen = traced(connection, lambda: migrate(connection, True))
    assert not writes(seen), (label, writes(seen))

# --- idempotent plans still rebuild when something real is left to do -------------------------------
connection = build()
migrate(connection, True)
_, seen = traced(connection, lambda: migrate(connection, True, lambda plan: add_column(plan, Column("tail", "TEXT", default="'t'"))))
assert any(s.lstrip().upper().startswith("CREATE TABLE") for s in seen), seen
columns, indexes, rows = shape(connection)
assert [c[0] for c in columns] == ["id", "label", "n", "score", "tail"], columns
assert indexes == INDEXES, indexes
assert rows == [(1, "a", 10, 0, "t"), (2, "b", 20, 0, "t")], rows

connection = build()
migrate(connection, True)
plan = Plan(connection, "items", new_name="items2", idempotent=True)
apply(plan)
assert tables(connection) == ["items2"], tables(connection)
assert shape(connection, "items2")[2] == ROWS

# --- default mode: the same re-run keeps raising the published errors ------------------------------
default_calls = [
    ("add existing", lambda plan: add_column(plan, Column("score", "INTEGER", default="0")), "already exists"),
    ("drop missing", lambda plan: drop_column(plan, "legacy"), "unknown column"),
    ("rename missing", lambda plan: rename_column(plan, "name", "label"), "unknown column"),
]
for label, call, fragment in default_calls:
    connection = build()
    migrate(connection, True)
    plan = Plan(connection, "items", idempotent=False)
    before = snapshot(connection)
    try:
        call(plan)
    except CommandError as error:
        assert fragment in str(error), (label, str(error))
    else:
        raise AssertionError("accepted in default mode: " + label)
    assert snapshot(connection) == before, label

for label, queue, fragment in (
    ("create existing", lambda plan: create_index(plan, "ix_label", ["label"], unique=True), "already in use"),
    ("rename missing index", lambda plan: rename_index(plan, "ix_old", "ix_n"), "unknown index"),
):
    connection = build()
    migrate(connection, True)
    plan = Plan(connection, "items", idempotent=False)
    before = snapshot(connection)
    try:
        queue(plan)
        apply(plan)
    except CommandError as error:
        assert fragment in str(error), (label, str(error))
    else:
        raise AssertionError("accepted in default mode: " + label)
    assert snapshot(connection) == before, label

connection = build()
migrate(connection, True)
_, seen = traced(connection, lambda: apply(Plan(connection, "items", idempotent=False)))
assert any(s.lstrip().upper().startswith("CREATE TABLE") for s in seen), "default no-op rebuild executed no DDL"
assert shape(connection)[0] == MIGRATED and shape(connection)[1] == INDEXES

# --- idempotent mode still rejects what cannot be a re-run ---------------------------------------------
connection = build()
migrate(connection, True)
before = snapshot(connection)
errors = [
    ("rename unknown to unknown", lambda plan: rename_column(plan, "ghost", "phantom"), "unknown column"),
    ("rename onto live column", lambda plan: rename_column(plan, "label", "n"), "already in use"),
    ("add twice", lambda plan: (add_column(plan, Column("fresh", "TEXT")), add_column(plan, Column("fresh", "TEXT"))), "already added"),
    ("add NOT NULL without default", lambda plan: add_column(plan, Column("req", "TEXT", not_null=True)), "requires a default"),
    ("add with unknown anchor", lambda plan: add_column(plan, Column("fresh", "TEXT"), insert_after="ghost"), "unknown anchor"),
    ("index name with another definition", lambda plan: create_index(plan, "ix_label", ["n"]), "already in use"),
    ("index name with another uniqueness", lambda plan: create_index(plan, "ix_n", ["n"], unique=True), "already in use"),
    ("rename unknown index to unknown", lambda plan: rename_index(plan, "ix_ghost", "ix_phantom"), "unknown index"),
    ("index over unknown column", lambda plan: create_index(plan, "ix_bad", ["ghost"]), "unknown columns"),
]
for label, queue, fragment in errors:
    plan = Plan(connection, "items", idempotent=True)
    try:
        queue(plan)
        apply(plan)
    except CommandError as error:
        assert fragment in str(error), (label, fragment, str(error))
    else:
        raise AssertionError("accepted in idempotent mode: " + label)
    assert snapshot(connection) == before, label
    assert tables(connection) == ["items"], (label, tables(connection))

# --- if_not_exists and an identical request both leave the existing index alone ----------------------
connection = build()
migrate(connection, True)
plan = Plan(connection, "items", idempotent=True)
create_index(plan, "ix_label", ["n"], if_not_exists=True)
create_index(plan, "ix_label", ["label"], unique=True)
before = snapshot(connection)
_, seen = traced(connection, lambda: apply(plan))
assert not writes(seen), writes(seen)
assert snapshot(connection) == before

print("future-5 idempotent plans ok")
PY
"${PYTHON:-python3}" "$work/test_future_5.py"
