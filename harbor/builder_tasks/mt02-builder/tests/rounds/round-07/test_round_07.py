import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_07_reorder_groups_are_normalized():
    from sqlitebatch import check_reorder
    assert check_reorder({"id", "name"}, (["name", "id"],)) == (("name", "id"),)
    assert check_reorder({"id"}, ()) == ()
    assert check_reorder({"id"}, None) == ()
    with pytest.raises(TypeError):
        check_reorder({"id"}, "id")
