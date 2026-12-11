import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_35_colliding_index_definition_is_rejected():
    from sqlitebatch import CommandError, Plan, apply, create_index
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, a TEXT, n INTEGER)")
    connection.execute("CREATE INDEX ix_n ON items (n)")
    connection.execute("INSERT INTO items VALUES (1, 'x', 5)")
    plan = Plan(connection, "items")
    create_index(plan, "ix_n", ["a"])
    with pytest.raises(CommandError, match="already in use"):
        apply(plan)
    assert _index_names(connection, "items") == {"ix_n": ["n"]}
    assert connection.execute("SELECT n FROM items").fetchone()[0] == 5
    connection.close()
