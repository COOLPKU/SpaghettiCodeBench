import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_32_indexes_on_dropped_columns_are_pruned():
    from sqlitebatch import Plan, apply, drop_column
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, a TEXT, n INTEGER)")
    connection.execute("CREATE INDEX ix_a ON items (a)")
    connection.execute("CREATE INDEX ix_n ON items (n)")
    connection.executemany("INSERT INTO items VALUES (?, ?, ?)", [(1, "x", 5), (2, "y", 7)])
    plan = Plan(connection, "items")
    drop_column(plan, "a")
    apply(plan)
    assert _index_names(connection, "items") == {"ix_n": ["n"]}
    assert [row[1] for row in connection.execute("PRAGMA table_info(items)")] == ["id", "n"]
    connection.close()
