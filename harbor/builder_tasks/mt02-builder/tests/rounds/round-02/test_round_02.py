import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_02_long_temp_name_is_bounded_and_collision_safe():
    import hashlib
    from sqlitebatch import temp_table_name
    source = "t" * 100
    value = temp_table_name(source)
    assert len(value) == 50
    assert value == "_sqlitebatch_tmp_" + "t" * 24 + "_" + hashlib.sha1(source.encode("utf-8")).hexdigest()[:8]
    assert temp_table_name("t" * 99 + "x") != value
