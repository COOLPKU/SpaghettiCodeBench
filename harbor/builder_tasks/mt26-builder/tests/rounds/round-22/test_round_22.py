import pytest


def test_read_many_bytes_returns_raw_values(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "a.txt").write_bytes(b"A")
    (tmp_path / "b.txt").write_bytes(b"B")
    root = DataRoot(tmp_path)
    assert root.read_many_bytes(["b.txt", "a.txt"]) == [("b.txt", b"B"), ("a.txt", b"A")]
    assert root.read_many_bytes([]) == []
