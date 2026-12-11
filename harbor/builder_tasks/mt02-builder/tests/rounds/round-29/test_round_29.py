import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_29_queued_index_is_created():
    from sqlitebatch import Plan, apply, create_index
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, n INTEGER)")
    connection.execute("INSERT INTO items VALUES (1, 5)")
    plan = Plan(connection, "items")
    create_index(plan, "ix_n", ["n"])
    apply(plan)
    assert _index_names(connection, "items") == {"ix_n": ["n"]}
    connection.close()
