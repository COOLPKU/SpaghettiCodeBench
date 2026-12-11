import pytest


def test_select_csv_columns_uses_requested_order(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "records.csv").write_text("id,name\n1,Ada\n2,Lin\n", encoding="utf-8")
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert root.select_csv_columns("records.csv", ["name"]) == [{"name": "Ada"}, {"name": "Lin"}]
    assert root.select_csv_columns("records.csv", ["name", "id"]) == [
        {"name": "Ada", "id": "1"},
        {"name": "Lin", "id": "2"},
    ]
    with pytest.raises(KeyError) as error:
        root.select_csv_columns("records.csv", ["missing"])
    assert error.value.args == ("missing",)
    assert root.select_csv_columns("empty.csv", ["id"]) == []
