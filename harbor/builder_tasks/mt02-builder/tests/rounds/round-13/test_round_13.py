import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_13_plan_reflects_columns_and_validates_reorder():
    from sqlitebatch import CommandError, Plan
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER, name TEXT)")
    plan = Plan(connection, "items")
    assert [column.name for column in plan.source_columns] == ["id", "name"]
    assert Plan(connection, "items", reorder=(("name", "id"),)).reorder == (("name", "id"),)
    with pytest.raises(CommandError, match="unknown columns"):
        Plan(connection, "items", reorder=(("missing",),))
    connection.close()
