import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_01_short_temp_name_uses_bounded_prefix():
    from sqlitebatch import temp_table_name
    assert temp_table_name("users") == "_sqlitebatch_tmp_users"
    assert temp_table_name("t" * 40).startswith("_sqlitebatch_tmp_")
    assert len(temp_table_name("t" * 40)) <= 50
