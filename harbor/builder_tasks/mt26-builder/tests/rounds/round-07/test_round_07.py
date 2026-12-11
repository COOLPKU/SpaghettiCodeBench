import pytest


def test_read_bytes_returns_complete_content(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "data.bin").write_bytes(b"abcdef")
    (tmp_path / "empty.bin").write_bytes(b"")
    root = DataRoot(tmp_path)
    assert root.read_bytes("data.bin") == b"abcdef"
    assert root.read_bytes("empty.bin") == b""
