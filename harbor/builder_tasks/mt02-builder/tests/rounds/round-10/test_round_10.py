import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_10_unknown_reorder_columns_are_sorted_and_unique():
    from sqlitebatch import CommandError, check_reorder
    with pytest.raises(CommandError) as failure:
        check_reorder({"id"}, (("z_missing", "id", "a_missing", "z_missing"),))
    message = str(failure.value)
    assert message.count("'a_missing'") == 1
    assert message.count("'z_missing'") == 1
    assert message.index("'a_missing'") < message.index("'z_missing'")
