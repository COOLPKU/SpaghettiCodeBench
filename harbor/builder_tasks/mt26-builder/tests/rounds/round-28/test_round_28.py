import pytest


def test_filter_csv_rows_keeps_matching_records(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "records.csv").write_text("id,name\n1,Ada\n2,Lin\n", encoding="utf-8")
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert list(root.filter_csv_rows("records.csv", lambda row: row["id"] == "2")) == [
        {"id": "2", "name": "Lin"}
    ]
    assert list(root.filter_csv_rows("records.csv", lambda row: False)) == []
    assert list(root.filter_csv_rows("empty.csv", lambda row: True)) == []
