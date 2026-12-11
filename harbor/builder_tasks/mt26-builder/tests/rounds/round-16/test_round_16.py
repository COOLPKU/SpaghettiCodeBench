import pytest


def test_iter_byte_lines_keeps_raw_bytes(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "raw.bin").write_bytes(b"a\nb\x00c")
    (tmp_path / "empty.bin").write_bytes(b"")
    root = DataRoot(tmp_path)
    assert list(root.iter_byte_lines("raw.bin")) == [b"a\n", b"b\x00c"]
    assert list(root.iter_byte_lines("empty.bin")) == []
