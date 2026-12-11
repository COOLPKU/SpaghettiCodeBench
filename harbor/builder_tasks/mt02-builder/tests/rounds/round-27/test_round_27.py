import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_27_conflicting_anchors_are_rejected():
    from sqlitebatch import Column, CommandError, Plan, add_column
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, name TEXT)")
    plan = Plan(connection, "items")
    with pytest.raises(CommandError, match="conflicting placement"):
        add_column(plan, Column("score", "INTEGER"), insert_before="name", insert_after="id")
    connection.close()
