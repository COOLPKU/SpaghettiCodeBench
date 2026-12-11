import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_40_failed_rebuild_rolls_back_completely():
    from sqlitebatch import Plan, apply, create_index
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, n INTEGER)")
    connection.executemany("INSERT INTO items VALUES (?, ?)", [(1, 5), (2, 7)])
    connection.execute("CREATE TABLE taken (value TEXT)")
    connection.execute("INSERT INTO taken VALUES ('keep')")
    with pytest.raises(sqlite3.OperationalError):
        apply(Plan(connection, "items", new_name="taken"))
    tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert tables == {"items", "taken"}
    assert connection.execute("SELECT sum(n) FROM items").fetchone()[0] == 12
    assert connection.execute("SELECT value FROM taken").fetchone()[0] == "keep"

    plan = Plan(connection, "items")
    create_index(plan, "ix_unique", ["n"], unique=True)
    connection.execute("UPDATE items SET n = 7")
    with pytest.raises(sqlite3.IntegrityError):
        apply(plan)
    assert _index_names(connection, "items") == {}
    assert connection.execute("SELECT count(*) FROM items").fetchone()[0] == 2
    connection.close()
