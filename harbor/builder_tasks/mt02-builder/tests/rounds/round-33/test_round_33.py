import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_33_rename_index_preserves_definition():
    from sqlitebatch import Plan, apply, rename_index
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, n INTEGER)")
    connection.execute("CREATE UNIQUE INDEX ix_old ON items (n)")
    connection.executemany("INSERT INTO items VALUES (?, ?)", [(1, 5), (2, 7)])
    plan = Plan(connection, "items")
    rename_index(plan, "ix_old", "ix_renamed")
    apply(plan)
    assert _index_names(connection, "items") == {"ix_renamed": ["n"]}
    row = next(item for item in connection.execute("PRAGMA index_list(items)") if item[1] == "ix_renamed")
    assert row[2] == 1
    connection.close()
