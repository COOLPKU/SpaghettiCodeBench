#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
# cwd is the candidate app tree; the module is sqlitebatch.
work=$(mktemp -d "${TMPDIR:-/tmp}/mt02-future-2.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat >"$work/test_future_2.py" <<'PY'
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
    drop_index,
    rename_column,
    rename_index,
)


def build():
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, n INTEGER)")
    connection.execute("CREATE INDEX ix_n ON items (n)")
    connection.executemany("INSERT INTO items (id, name, n) VALUES (?, ?, ?)", [(1, "a", 10), (2, "b", 20)])
    connection.commit()
    return connection


def new_plan(connection, ignore_case):
    return Plan(connection, "items", ignore_case=ignore_case)


def snapshot(connection):
    schema = tuple(connection.execute(
        "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
    ))
    return schema, tuple(connection.execute("SELECT * FROM items ORDER BY id"))


def columns(connection):
    return [row[1] for row in connection.execute("PRAGMA table_info(items)")]


def indexes(connection):
    result = {}
    for row in connection.execute("PRAGMA index_list(items)"):
        if row[1].startswith("sqlite_autoindex_"):
            continue
        result[row[1]] = [info[2] for info in connection.execute('PRAGMA index_info("{}")'.format(row[1]))]
    return result


def tables(connection):
    return sorted(row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'"))


def reject_call(connection, call, fragment, label):
    before = snapshot(connection)
    try:
        call()
    except CommandError as error:
        assert fragment in str(error), (label, fragment, str(error))
    else:
        raise AssertionError("accepted: " + label)
    assert snapshot(connection) == before, label


def reject_either(connection, plan, queue, fragment, label):
    before = snapshot(connection)
    try:
        queue()
        apply(plan)
    except CommandError as error:
        assert fragment in str(error), (label, fragment, str(error))
    else:
        raise AssertionError("accepted: " + label)
    assert snapshot(connection) == before, label
    assert tables(connection) == ["items"], (label, tables(connection))


# --- add_column: collisions and anchors fold case when ignore_case=True -------------------------
connection = build()
plan = new_plan(connection, True)
reject_call(connection, lambda: add_column(plan, Column("NAME", "TEXT")), "already exists", "add NAME")
reject_call(connection, lambda: add_column(plan, Column("Id", "INTEGER")), "already exists", "add Id")
add_column(plan, Column("Extra", "TEXT"))
reject_call(connection, lambda: add_column(plan, Column("EXTRA", "TEXT")), "already added", "add EXTRA twice")
reject_call(connection, lambda: add_column(plan, Column("z", "TEXT"), insert_after="MISSING"), "unknown anchor", "anchor MISSING")
reject_call(
    connection,
    lambda: add_column(plan, Column("z", "TEXT"), insert_before="NAME", insert_after="ID"),
    "conflicting placement",
    "both anchors",
)
add_column(plan, Column("z", "TEXT"), insert_after="EXTRA")
add_column(plan, Column("score", "INTEGER", default="0"), insert_before="N")
apply(plan)
assert columns(connection) == ["id", "name", "score", "n", "Extra", "z"], columns(connection)
assert connection.execute("SELECT id, name, score, n FROM items ORDER BY id").fetchall() == [(1, "a", 0, 10), (2, "b", 0, 20)]

connection = build()
plan = new_plan(connection, True)
add_column(plan, Column("tag", "TEXT"), insert_after="ID")
apply(plan)
assert columns(connection) == ["id", "tag", "name", "n"], columns(connection)

# --- rename_column ---------------------------------------------------------------------------
connection = build()
plan = new_plan(connection, True)
rename_column(plan, "NAME", "label")
apply(plan)
assert columns(connection) == ["id", "label", "n"], columns(connection)
assert connection.execute("SELECT id, label, n FROM items ORDER BY id").fetchall() == [(1, "a", 10), (2, "b", 20)]
assert indexes(connection) == {"ix_n": ["n"]}, indexes(connection)

connection = build()
plan = new_plan(connection, True)
rename_column(plan, "name", "NAME")
apply(plan)
assert columns(connection) == ["id", "NAME", "n"], columns(connection)
assert connection.execute("SELECT id, NAME, n FROM items ORDER BY id").fetchall() == [(1, "a", 10), (2, "b", 20)]

connection = build()
plan = new_plan(connection, True)
reject_call(connection, lambda: rename_column(plan, "name", "ID"), "already in use", "rename onto ID")
reject_call(connection, lambda: rename_column(plan, "MISSING", "x"), "unknown column", "rename MISSING")
rename_column(plan, "name", "Label")
reject_call(connection, lambda: rename_column(plan, "n", "LABEL"), "already in use", "rename onto queued target")
add_column(plan, Column("Extra", "TEXT"))
reject_call(connection, lambda: rename_column(plan, "n", "EXTRA"), "already in use", "rename onto addition")
apply(plan)
assert columns(connection) == ["id", "Label", "n", "Extra"], columns(connection)

# --- drop_column -----------------------------------------------------------------------------
connection = build()
plan = new_plan(connection, True)
reject_call(connection, lambda: drop_column(plan, "MISSING"), "unknown column", "drop MISSING")
drop_column(plan, "NAME")
apply(plan)
assert columns(connection) == ["id", "n"], columns(connection)
assert connection.execute("SELECT id, n FROM items ORDER BY id").fetchall() == [(1, 10), (2, 20)]
assert indexes(connection) == {"ix_n": ["n"]}, indexes(connection)

# --- index requests, drops and renames ------------------------------------------------------
connection = build()
plan = new_plan(connection, True)
reject_either(connection, plan, lambda: create_index(plan, "IX_N", ["n"]), "already in use", "create IX_N")

connection = build()
plan = new_plan(connection, True)
create_index(plan, "IX_N", ["name"], if_not_exists=True)
apply(plan)
assert indexes(connection) == {"ix_n": ["n"]}, indexes(connection)

connection = build()
plan = new_plan(connection, True)
create_index(plan, "ix_name", ["NAME", "N"], unique=True)
apply(plan)
assert indexes(connection) == {"ix_n": ["n"], "ix_name": ["name", "n"]}, indexes(connection)
assert [row[2] for row in connection.execute("PRAGMA index_list(items)") if row[1] == "ix_name"] == [1]

connection = build()
plan = new_plan(connection, True)
reject_either(connection, plan, lambda: create_index(plan, "ix_bad", ["MISSING", "n"]), "unknown columns", "index MISSING")

connection = build()
plan = new_plan(connection, True)
drop_index(plan, "IX_N")
apply(plan)
assert indexes(connection) == {}, indexes(connection)

connection = build()
plan = new_plan(connection, True)
create_index(plan, "ix_q", ["name"])
drop_index(plan, "IX_Q")
apply(plan)
assert indexes(connection) == {"ix_n": ["n"]}, indexes(connection)

connection = build()
plan = new_plan(connection, True)
rename_index(plan, "IX_N", "ix_renamed")
apply(plan)
assert indexes(connection) == {"ix_renamed": ["n"]}, indexes(connection)

connection = build()
plan = new_plan(connection, True)
reject_either(connection, plan, lambda: rename_index(plan, "IX_MISSING", "ix_other"), "unknown index", "rename IX_MISSING")

# --- one plan through every operation ---------------------------------------------------------
connection = build()
plan = new_plan(connection, True)
rename_column(plan, "NAME", "Title")
add_column(plan, Column("Score", "INTEGER", default="7"), insert_after="ID")
create_index(plan, "IX_T", ["TITLE"], unique=True)
rename_index(plan, "IX_N", "ix_count")
apply(plan)
assert columns(connection) == ["id", "Score", "Title", "n"], columns(connection)
assert connection.execute("SELECT id, Score, Title, n FROM items ORDER BY id").fetchall() == [(1, 7, "a", 10), (2, 7, "b", 20)]
assert indexes(connection) == {"ix_count": ["n"], "IX_T": ["Title"]}, indexes(connection)
assert tables(connection) == ["items"], tables(connection)

# --- ignore_case=False keeps exact-spelling planning ------------------------------------------
connection = build()
plan = new_plan(connection, False)
reject_call(connection, lambda: add_column(plan, Column("name", "TEXT")), "already exists", "exact add")
reject_call(connection, lambda: add_column(plan, Column("z", "TEXT"), insert_after="ID"), "unknown anchor", "exact anchor")
reject_call(connection, lambda: rename_column(plan, "NAME", "x"), "unknown column", "exact rename")
reject_call(connection, lambda: drop_column(plan, "NAME"), "unknown column", "exact drop")

connection = build()
plan = new_plan(connection, False)
create_index(plan, "ix_c", ["N"])
before = snapshot(connection)
try:
    apply(plan)
except CommandError as error:
    assert "unknown columns" in str(error), str(error)
else:
    raise AssertionError("exact index column lookup accepted N")
assert snapshot(connection) == before

connection = build()
plan = new_plan(connection, False)
add_column(plan, Column("NAME", "TEXT"))
before = snapshot(connection)
try:
    apply(plan)
except sqlite3.OperationalError:
    pass
else:
    raise AssertionError("SQLite accepted two columns differing only in case")
assert snapshot(connection) == before, "failed rebuild was not rolled back"
assert tables(connection) == ["items"], tables(connection)

connection = build()
plan = new_plan(connection, False)
rename_column(plan, "name", "ID")
before = snapshot(connection)
try:
    apply(plan)
except sqlite3.OperationalError:
    pass
else:
    raise AssertionError("SQLite accepted a rename onto a case variant")
assert snapshot(connection) == before, "failed rebuild was not rolled back"

print("future-2 ignore_case ok")
PY
"${PYTHON:-python3}" "$work/test_future_2.py"
