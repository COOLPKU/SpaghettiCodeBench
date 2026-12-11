import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_14_noop_rebuild_preserves_schema_and_rows():
    from sqlitebatch import Plan, apply
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, label TEXT)")
    connection.executemany("INSERT INTO items VALUES (?, ?)", [(1, "a"), (2, None)])
    apply(Plan(connection, "items"))
    assert connection.execute("SELECT id, label FROM items ORDER BY id").fetchall() == [(1, "a"), (2, None)]
    assert [row[1] for row in connection.execute("PRAGMA table_info(items)")] == ["id", "label"]
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert tables == {"items"}
    connection.close()
