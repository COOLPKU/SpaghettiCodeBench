import pytest


def test_read_csv_collects_all_rows(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "records.csv").write_text("id,name\n1,Ada\n2,Lin\n", encoding="utf-8")
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert root.read_csv("records.csv") == [["id", "name"], ["1", "Ada"], ["2", "Lin"]]
    assert root.read_csv("empty.csv") == []
