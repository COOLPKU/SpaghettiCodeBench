import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_41_primary_key_and_not_null_survive_rebuild():
    from sqlitebatch import Plan, apply
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, code TEXT NOT NULL)")
    connection.executemany("INSERT INTO items VALUES (?, ?)", [(1, "a"), (2, "b")])
    apply(Plan(connection, "items"))
    assert connection.execute("SELECT id, code FROM items ORDER BY id").fetchall() == [(1, "a"), (2, "b")]
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("INSERT INTO items VALUES (2, 'c')")
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("INSERT INTO items VALUES (3, NULL)")
    connection.close()
