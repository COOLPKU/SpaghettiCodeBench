import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_04_plan_validates_its_generated_temp_name(monkeypatch):
    import sqlitebatch
    from sqlitebatch import CommandError, Plan
    connection = sqlite3.connect(":memory:")
    assert Plan(connection, "users").temp_name == "_sqlitebatch_tmp_users"
    monkeypatch.setattr(sqlitebatch, "temp_table_name", lambda name: name)
    with pytest.raises(CommandError, match="must differ"):
        Plan(connection, "users")
    connection.close()
