import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_28_rebuild_keeps_existing_indexes():
    from sqlitebatch import Plan, apply
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, n INTEGER)")
    connection.execute("CREATE INDEX ix_n ON items (n)")
    connection.executemany("INSERT INTO items VALUES (?, ?)", [(1, 5), (2, 7)])
    apply(Plan(connection, "items"))
    assert _index_names(connection, "items") == {"ix_n": ["n"]}
    assert connection.execute("SELECT sum(n) FROM items").fetchone()[0] == 12
    connection.close()
