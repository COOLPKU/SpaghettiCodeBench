import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_30_index_on_unknown_column_is_rejected():
    from sqlitebatch import CommandError, Plan, apply, create_index
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER)")
    connection.execute("INSERT INTO items VALUES (1)")
    plan = Plan(connection, "items")
    create_index(plan, "ix_bad", ["missing"])
    with pytest.raises(CommandError, match="unknown columns"):
        apply(plan)
    assert _index_names(connection, "items") == {}
    assert connection.execute("SELECT count(*) FROM items").fetchone()[0] == 1
    connection.close()
