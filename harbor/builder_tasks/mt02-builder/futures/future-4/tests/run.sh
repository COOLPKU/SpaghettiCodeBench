#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
# cwd is the candidate app tree; the module is sqlitebatch.
work=$(mktemp -d "${TMPDIR:-/tmp}/mt02-future-4.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat >"$work/test_future_4.py" <<'PY'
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
    drop_column,
    rename_column,
    set_primary_key,
)

ROWS = [("n", 1, "a", 10), ("n", 2, "b", 20), ("s", 1, "c", 30)]


def build(rows=ROWS):
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE grid (region TEXT NOT NULL, code INTEGER NOT NULL, label TEXT, n INTEGER, "
        "PRIMARY KEY (code, region), CONSTRAINT ck_n CHECK (n > 0))"
    )
    connection.execute("CREATE INDEX ix_n ON grid (n)")
    connection.executemany("INSERT INTO grid VALUES (?, ?, ?, ?)", rows)
    connection.commit()
    return connection


def key_of(connection, table="grid"):
    return {row[1]: row[5] for row in connection.execute("PRAGMA table_info({})".format(table)) if row[5]}


def columns(connection, table="grid"):
    return [row[1] for row in connection.execute("PRAGMA table_info({})".format(table))]


def snapshot(connection):
    schema = tuple(connection.execute(
        "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
    ))
    return schema, tuple(connection.execute("SELECT * FROM grid ORDER BY region, code"))


def tables(connection):
    return sorted(row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'"))


def rejects(connection, statement, params=()):
    try:
        connection.execute(statement, params)
    except sqlite3.IntegrityError:
        return True
    return False


def accepts(connection, statement, params=()):
    try:
        connection.execute(statement, params)
    except sqlite3.IntegrityError:
        return False
    return True


# --- a reflected composite key survives a no-op rebuild, in key order -----------------------------
connection = build()
assert key_of(connection) == {"code": 1, "region": 2}
apply(Plan(connection, "grid"))
assert key_of(connection) == {"code": 1, "region": 2}, key_of(connection)
assert columns(connection) == ["region", "code", "label", "n"], columns(connection)
assert connection.execute("SELECT * FROM grid ORDER BY region, code").fetchall() == sorted(ROWS)
assert rejects(connection, "INSERT INTO grid VALUES ('n', 1, 'x', 5)"), "duplicate full key accepted"
assert accepts(connection, "INSERT INTO grid VALUES ('s', 2, 'x', 5)"), "distinct full key rejected"
assert accepts(connection, "INSERT INTO grid VALUES ('w', 1, 'y', 6)"), "shared code component rejected"
assert rejects(connection, "INSERT INTO grid VALUES ('w', 3, 'z', -1)"), "CHECK constraint lost"
assert rejects(connection, "INSERT INTO grid VALUES (NULL, 4, 'z', 1)"), "NOT NULL lost"
assert [row[1] for row in connection.execute("PRAGMA index_list(grid)") if not row[1].startswith("sqlite_")] == ["ix_n"]
assert tables(connection) == ["grid"], tables(connection)

# --- the key follows renames, survives drops of other columns and additions -----------------------
connection = build()
plan = Plan(connection, "grid")
rename_column(plan, "region", "area")
rename_column(plan, "code", "num")
drop_column(plan, "label")
add_column(plan, Column("extra", "TEXT", default="'x'"), insert_before="n")
apply(plan)
assert columns(connection) == ["area", "num", "extra", "n"], columns(connection)
assert key_of(connection) == {"num": 1, "area": 2}, key_of(connection)
assert connection.execute("SELECT area, num, extra, n FROM grid ORDER BY area, num").fetchall() == [
    ("n", 1, "x", 10), ("n", 2, "x", 20), ("s", 1, "x", 30)]
assert rejects(connection, "INSERT INTO grid VALUES ('n', 1, 'x', 5)")
assert accepts(connection, "INSERT INTO grid VALUES ('q', 1, 'x', 5)")

# --- dropping a key column shrinks the key; the rebuild then enforces the smaller key ---------------
connection = build()
plan = Plan(connection, "grid")
drop_column(plan, "region")
before = snapshot(connection)
try:
    apply(plan)
except sqlite3.IntegrityError:
    pass
else:
    raise AssertionError("shrunken key accepted duplicate code values")
assert snapshot(connection) == before, "failed rebuild was not rolled back"
assert key_of(connection) == {"code": 1, "region": 2}, key_of(connection)
assert tables(connection) == ["grid"], tables(connection)

connection = build([("n", 1, "a", 10), ("n", 2, "b", 20), ("s", 3, "c", 30)])
plan = Plan(connection, "grid")
drop_column(plan, "region")
apply(plan)
assert columns(connection) == ["code", "label", "n"], columns(connection)
assert key_of(connection) == {"code": 1}, key_of(connection)
assert rejects(connection, "INSERT INTO grid VALUES (1, 'x', 5)")
assert accepts(connection, "INSERT INTO grid VALUES (4, 'x', 5)")

# --- set_primary_key replaces the key: single column, composite, renamed and added columns --------------
connection = build()
plan = Plan(connection, "grid")
set_primary_key(plan, ["n"])
apply(plan)
assert key_of(connection) == {"n": 1}, key_of(connection)
assert connection.execute("SELECT * FROM grid ORDER BY region, code").fetchall() == sorted(ROWS)
assert rejects(connection, "INSERT INTO grid VALUES ('q', 9, 'x', 10)"), "new key not enforced"
assert accepts(connection, "INSERT INTO grid VALUES ('n', 1, 'x', 99)"), "old key still enforced"

connection = build()
plan = Plan(connection, "grid")
set_primary_key(plan, ["label", "region"])
apply(plan)
assert key_of(connection) == {"label": 1, "region": 2}, key_of(connection)
assert columns(connection) == ["region", "code", "label", "n"], columns(connection)
assert rejects(connection, "INSERT INTO grid VALUES ('n', 9, 'a', 5)")
assert accepts(connection, "INSERT INTO grid VALUES ('s', 9, 'a', 5)")
assert accepts(connection, "INSERT INTO grid VALUES ('n', 1, 'q', 5)")

connection = build()
plan = Plan(connection, "grid")
rename_column(plan, "label", "title")
add_column(plan, Column("ver", "INTEGER", not_null=True, default="1"))
set_primary_key(plan, ["title", "ver"])
set_primary_key(plan, ["region", "code", "ver"])
apply(plan)
assert columns(connection) == ["region", "code", "title", "n", "ver"], columns(connection)
assert key_of(connection) == {"region": 1, "code": 2, "ver": 3}, key_of(connection)
assert connection.execute("SELECT region, code, title, n, ver FROM grid ORDER BY region, code").fetchall() == [
    ("n", 1, "a", 10, 1), ("n", 2, "b", 20, 1), ("s", 1, "c", 30, 1)]
assert rejects(connection, "INSERT INTO grid VALUES ('n', 1, 'x', 5, 1)")
assert accepts(connection, "INSERT INTO grid VALUES ('n', 1, 'x', 5, 2)")

connection = sqlite3.connect(":memory:")
connection.execute("CREATE TABLE loose (a TEXT, b TEXT, v INTEGER)")
connection.executemany("INSERT INTO loose VALUES (?, ?, ?)", [("x", "p", 1), ("x", "q", 2), ("y", "p", 3)])
connection.commit()
plan = Plan(connection, "loose", new_name="keyed")
set_primary_key(plan, ("a", "b"))
apply(plan)
assert tables(connection) == ["keyed"], tables(connection)
assert key_of(connection, "keyed") == {"a": 1, "b": 2}, key_of(connection, "keyed")
assert connection.execute("SELECT a, b, v FROM keyed ORDER BY a, b").fetchall() == [("x", "p", 1), ("x", "q", 2), ("y", "p", 3)]
assert rejects(connection, "INSERT INTO keyed VALUES ('x', 'p', 9)")

connection = sqlite3.connect(":memory:")
connection.execute("CREATE TABLE solo (id INTEGER PRIMARY KEY, v TEXT)")
connection.execute("INSERT INTO solo VALUES (5, 'a')")
connection.commit()
apply(Plan(connection, "solo"))
assert key_of(connection, "solo") == {"id": 1}, key_of(connection, "solo")
connection.execute("INSERT INTO solo (v) VALUES ('b')")
assert connection.execute("SELECT id, v FROM solo ORDER BY id").fetchall() == [(5, "a"), (6, "b")]
assert rejects(connection, "INSERT INTO solo VALUES (5, 'dup')")

# --- invalid keys are CommandErrors before any DDL --------------------------------------------------
for label, bad in (
    ("bare string", "code"),
    ("empty", []),
    ("repeat", ["code", "code"]),
    ("non-string", ["code", 3]),
    ("empty name", [""]),
    ("not a sequence", 7),
):
    connection = build()
    plan = Plan(connection, "grid")
    before = snapshot(connection)
    try:
        set_primary_key(plan, bad)
    except CommandError:
        pass
    else:
        raise AssertionError("accepted: " + label)
    assert snapshot(connection) == before, label

for label, queue, fragment in (
    ("unknown", lambda plan: set_primary_key(plan, ["code", "zzz", "missing", "zzz2"]), "unknown columns"),
    ("old name after rename", lambda plan: (rename_column(plan, "region", "area"), set_primary_key(plan, ["region"])), "unknown columns"),
    ("dropped column", lambda plan: (drop_column(plan, "label"), set_primary_key(plan, ["label"])), "unknown columns"),
):
    connection = build()
    plan = Plan(connection, "grid")
    before = snapshot(connection)
    try:
        queue(plan)
        apply(plan)
    except CommandError as error:
        assert fragment in str(error), (label, str(error))
        if label == "unknown":
            text = str(error)
            assert "missing" in text and "zzz" in text and "zzz2" in text, text
            assert text.index("missing") < text.index("zzz") < text.index("zzz2"), text
    else:
        raise AssertionError("accepted: " + label)
    assert snapshot(connection) == before, label
    assert tables(connection) == ["grid"], (label, tables(connection))

connection = build()
plan = Plan(connection, "grid")
set_primary_key(plan, ["region"])
before = snapshot(connection)
try:
    apply(plan)
except sqlite3.IntegrityError:
    pass
else:
    raise AssertionError("duplicate region values accepted as a primary key")
assert snapshot(connection) == before, "failed rebuild was not rolled back"
assert key_of(connection) == {"code": 1, "region": 2}, key_of(connection)
assert tables(connection) == ["grid"], tables(connection)

print("future-4 set_primary_key ok")
PY
"${PYTHON:-python3}" "$work/test_future_4.py"
