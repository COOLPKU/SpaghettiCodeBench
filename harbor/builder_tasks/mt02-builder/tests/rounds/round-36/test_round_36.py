import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_36_unique_index_request_is_enforced():
    from sqlitebatch import Plan, apply, create_index
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, n INTEGER)")
    connection.executemany("INSERT INTO items VALUES (?, ?)", [(1, 5), (2, 7)])
    plan = Plan(connection, "items")
    create_index(plan, "ix_unique", ["n"], unique=True)
    apply(plan)
    assert _index_names(connection, "items") == {"ix_unique": ["n"]}
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("INSERT INTO items VALUES (3, 5)")
    connection.close()
