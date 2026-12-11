import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_39_dropping_check_referenced_column_is_rejected():
    from sqlitebatch import CommandError, Plan, apply, drop_column
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, n INTEGER, CONSTRAINT ck_n CHECK (n > 0))")
    connection.execute("INSERT INTO items VALUES (1, 5)")
    plan = Plan(connection, "items")
    drop_column(plan, "n")
    with pytest.raises(CommandError, match="constraint"):
        apply(plan)
    assert [row[1] for row in connection.execute("PRAGMA table_info(items)")] == ["id", "n"]
    assert connection.execute("SELECT n FROM items").fetchone()[0] == 5
    connection.close()
