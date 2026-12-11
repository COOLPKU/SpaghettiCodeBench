import pytest


def test_csv_header_returns_first_row_only(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "records.csv").write_text("id,name\n1,Ada\n", encoding="utf-8")
    (tmp_path / "semi.csv").write_text("id;name\n1;Ada\n", encoding="utf-8")
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert root.csv_header("records.csv") == ["id", "name"]
    assert root.csv_header("semi.csv", delimiter=";") == ["id", "name"]
    assert root.csv_header("empty.csv") == []
