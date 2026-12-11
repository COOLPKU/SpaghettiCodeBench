import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_15_added_column_is_appended_and_backfilled():
    from sqlitebatch import Column, Plan, add_column, apply
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER)")
    connection.executemany("INSERT INTO items VALUES (?)", [(1,), (2,)])
    plan = Plan(connection, "items")
    add_column(plan, Column("visits", "INTEGER", default="0"))
    add_column(plan, Column("note", "TEXT"))
    apply(plan)
    assert connection.execute("SELECT id, visits, note FROM items ORDER BY id").fetchall() == [(1, 0, None), (2, 0, None)]
    connection.execute("INSERT INTO items (id) VALUES (3)")
    assert connection.execute("SELECT visits FROM items WHERE id = 3").fetchone()[0] == 0
    connection.close()
