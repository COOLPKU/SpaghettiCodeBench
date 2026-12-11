import pytest


def test_count_csv_rows_excludes_header(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "records.csv").write_text("id,name\n1,Ada\n2,Lin\n", encoding="utf-8")
    (tmp_path / "header.csv").write_text("id,name\n", encoding="utf-8")
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert root.count_csv_rows("records.csv") == 2
    assert root.count_csv_rows("header.csv") == 0
    assert root.count_csv_rows("empty.csv") == 0
