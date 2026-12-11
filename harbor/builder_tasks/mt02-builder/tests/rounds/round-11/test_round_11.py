import sqlite3
import pytest


def _index_names(connection, table):
    return {
        row[1]: [info[2] for info in connection.execute(f"PRAGMA index_info({row[1]!r})")]
        for row in connection.execute(f"PRAGMA index_list({table!r})")
        if not row[1].startswith("sqlite_autoindex_")
    }


def test_round_11_identifiers_are_double_quoted_and_escaped():
    from sqlitebatch import CommandError, quote_ident
    assert quote_ident("users") == '"users"'
    assert quote_ident('odd"name') == '"odd""name"'
    with pytest.raises(CommandError, match="non-empty"):
        quote_ident("")
