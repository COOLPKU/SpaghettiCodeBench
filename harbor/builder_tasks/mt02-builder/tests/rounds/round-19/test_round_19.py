import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_19_rename_column_moves_schema_and_values():
    from sqlitebatch import Plan, apply, rename_column
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, name TEXT)")
    connection.executemany("INSERT INTO items VALUES (?, ?)", [(1, "a"), (2, "b")])
    plan = Plan(connection, "items")
    rename_column(plan, "name", "label")
    apply(plan)
    assert [row[1] for row in connection.execute("PRAGMA table_info(items)")] == ["id", "label"]
    assert connection.execute("SELECT id, label FROM items ORDER BY id").fetchall() == [(1, "a"), (2, "b")]
    connection.close()
