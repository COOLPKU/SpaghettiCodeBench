import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_12_reflection_reports_declared_schema():
    from sqlitebatch import reflect_columns
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, label TEXT NOT NULL DEFAULT 'x', score INTEGER DEFAULT 0)")
    columns = reflect_columns(connection, "items")
    assert [column.name for column in columns] == ["id", "label", "score"]
    assert columns[0].primary_key is True and columns[0].type_name == "INTEGER"
    assert columns[1].not_null is True and columns[1].default == "'x'"
    assert columns[2].default == "0"
    connection.close()
