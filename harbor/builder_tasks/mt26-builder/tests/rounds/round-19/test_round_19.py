import pytest


def test_read_range_returns_requested_slice(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "blob.bin").write_bytes(b"abcdef")
    root = DataRoot(tmp_path)
    assert root.read_range("blob.bin", 2, 3) == b"cde"
    assert root.read_range("blob.bin", 4) == b"ef"
    assert root.read_range("blob.bin", 10) == b""
    with pytest.raises(ValueError):
        root.read_range("blob.bin", -1)
    with pytest.raises(ValueError):
        root.read_range("blob.bin", 0, -1)
