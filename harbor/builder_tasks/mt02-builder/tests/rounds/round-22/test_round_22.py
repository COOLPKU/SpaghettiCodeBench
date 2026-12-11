import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_22_drop_unknown_column_is_diagnosed():
    from sqlitebatch import CommandError, Plan, drop_column
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER)")
    plan = Plan(connection, "items")
    with pytest.raises(CommandError, match="unknown column"):
        drop_column(plan, "missing")
    connection.close()
