import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_38_named_check_constraint_is_preserved():
    from sqlitebatch import Plan, apply
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, n INTEGER, CONSTRAINT ck_n CHECK (n > 0))")
    connection.execute("INSERT INTO items VALUES (1, 5)")
    apply(Plan(connection, "items"))
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("INSERT INTO items VALUES (2, -1)")
    assert connection.execute("SELECT id, n FROM items").fetchall() == [(1, 5)]
    connection.close()
