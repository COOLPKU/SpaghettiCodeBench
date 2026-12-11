import pytest


def test_read_lines_collects_all_lines(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "lines.txt").write_text("a\nb\n", encoding="utf-8")
    (tmp_path / "empty.txt").write_text("", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert root.read_lines("lines.txt") == ["a\n", "b\n"]
    assert root.read_lines("empty.txt") == []
