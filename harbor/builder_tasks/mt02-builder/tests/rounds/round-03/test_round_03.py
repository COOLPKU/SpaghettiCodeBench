import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


@pytest.mark.parametrize(
    "source,temp,message",
    [
        ("users", "", "cannot be empty"),
        ("users", "users", "must differ"),
        ("users", "x" * 51, "cannot exceed 50"),
    ],
)
def test_round_03_temp_name_validation(source, temp, message):
    from sqlitebatch import CommandError, validate_temp_name
    with pytest.raises(CommandError, match=message):
        validate_temp_name(source, temp)
    assert validate_temp_name("users", "_sqlitebatch_tmp_users") == "_sqlitebatch_tmp_users"
