import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_21_drop_column_removes_schema_and_values():
    from sqlitebatch import Plan, apply, drop_column
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, name TEXT, n INTEGER)")
    connection.executemany("INSERT INTO items VALUES (?, ?, ?)", [(1, "a", 5), (2, "b", 7)])
    plan = Plan(connection, "items")
    drop_column(plan, "name")
    apply(plan)
    assert [row[1] for row in connection.execute("PRAGMA table_info(items)")] == ["id", "n"]
    assert connection.execute("SELECT id, n FROM items ORDER BY id").fetchall() == [(1, 5), (2, 7)]
    connection.close()
