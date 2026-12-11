import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_08_reorder_rejects_unknown_columns():
    from sqlitebatch import CommandError, check_reorder
    with pytest.raises(CommandError, match="unknown columns"):
        check_reorder({"id"}, (("missing", "id"),))
    assert check_reorder({"id"}, (("id",),)) == (("id",),)
