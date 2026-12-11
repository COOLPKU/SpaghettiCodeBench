import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_09_reorder_rejects_repeated_columns():
    from sqlitebatch import CommandError, check_reorder
    with pytest.raises(CommandError, match="repeats columns"):
        check_reorder({"id", "name"}, (("id", "id"),))
    assert check_reorder({"id", "name"}, (("id",), ("name",))) == (("id",), ("name",))
