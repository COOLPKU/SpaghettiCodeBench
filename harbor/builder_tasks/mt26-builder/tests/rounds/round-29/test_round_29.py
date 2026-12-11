import pytest


def test_csv_batches_have_a_short_final_batch(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "records.csv").write_text("id,name\n1,Ada\n2,Lin\n", encoding="utf-8")
    (tmp_path / "empty.csv").write_text("", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert list(root.csv_batches("records.csv", 1)) == [
        [{"id": "1", "name": "Ada"}],
        [{"id": "2", "name": "Lin"}],
    ]
    assert list(root.csv_batches("records.csv", 5)) == [
        [{"id": "1", "name": "Ada"}, {"id": "2", "name": "Lin"}]
    ]
    assert list(root.csv_batches("empty.csv", 2)) == []
    with pytest.raises(ValueError):
        list(root.csv_batches("records.csv", 0))
