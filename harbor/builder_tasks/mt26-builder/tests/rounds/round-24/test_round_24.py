import pytest


def test_iter_csv_yields_header_and_rows(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "records.csv").write_text("id,name\n1,Ada\n2,Lin\n", encoding="utf-8")
    (tmp_path / "semi.csv").write_text("id;name\n1;Ada\n", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert list(root.iter_csv("records.csv")) == [["id", "name"], ["1", "Ada"], ["2", "Lin"]]
    assert list(root.iter_csv("semi.csv", delimiter=";")) == [["id", "name"], ["1", "Ada"]]
