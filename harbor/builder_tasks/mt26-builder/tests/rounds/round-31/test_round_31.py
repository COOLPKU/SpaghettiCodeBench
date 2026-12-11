import pytest


def test_iter_tsv_preserves_empty_fields(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "table.tsv").write_text("a\tb\n1\t2\n", encoding="utf-8")
    (tmp_path / "empty.tsv").write_text("a\tb\n1\t\n", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert list(root.iter_tsv("table.tsv")) == [["a", "b"], ["1", "2"]]
    assert list(root.iter_tsv("empty.tsv"))[1] == ["1", ""]
