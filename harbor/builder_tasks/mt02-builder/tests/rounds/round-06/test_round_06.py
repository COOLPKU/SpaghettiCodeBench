import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_06_copy_from_schema_must_match_target():
    from sqlitebatch import CommandError, Plan, Table
    connection = sqlite3.connect(":memory:")
    with pytest.raises(CommandError, match="copy_from table schema"):
        Plan(connection, "target", copy_from=Table("target", schema="other"))
    assert Plan(connection, "target", copy_from=Table("target", schema=None)).table == "target"
    connection.close()
