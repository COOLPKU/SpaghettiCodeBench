import pytest


def test_iter_lines_preserves_terminators(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "lines.txt").write_text("a\nb\r\nc", encoding="utf-8")
    root = DataRoot(tmp_path)
    lines = root.iter_lines("lines.txt")
    assert iter(lines) is lines
    assert list(lines) == ["a\n", "b\r\n", "c"]
