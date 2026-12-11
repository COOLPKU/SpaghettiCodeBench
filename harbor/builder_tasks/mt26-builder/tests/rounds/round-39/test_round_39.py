import pytest


def test_file_summaries_preserve_order_and_duplicates(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "data.txt").write_bytes(b"a\nb")
    (tmp_path / "empty.txt").write_bytes(b"")
    root = DataRoot(tmp_path)
    summaries = root.file_summaries(["data.txt", "empty.txt", "data.txt"])
    assert [item["path"] for item in summaries] == ["data.txt", "empty.txt", "data.txt"]
    assert summaries[0] == summaries[2]
    assert summaries[1]["size"] == 0
