import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_24_insert_after_places_added_column():
    from sqlitebatch import Column, Plan, add_column, apply
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, name TEXT)")
    connection.execute("INSERT INTO items VALUES (1, 'a')")
    plan = Plan(connection, "items")
    add_column(plan, Column("score", "INTEGER", default="0"), insert_after="id")
    apply(plan)
    assert [row[1] for row in connection.execute("PRAGMA table_info(items)")] == ["id", "score", "name"]
    assert connection.execute("SELECT score FROM items").fetchone()[0] == 0
    connection.close()
