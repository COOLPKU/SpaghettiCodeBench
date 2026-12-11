import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_37_new_name_renames_rebuilt_table():
    from sqlitebatch import Plan, apply
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, n INTEGER)")
    connection.execute("CREATE INDEX ix_n ON items (n)")
    connection.execute("INSERT INTO items VALUES (1, 5)")
    apply(Plan(connection, "items", new_name="renamed"))
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert tables == {"renamed"}
    assert connection.execute("SELECT n FROM renamed").fetchone()[0] == 5
    assert _index_names(connection, "renamed") == {"ix_n": ["n"]}
    connection.close()
