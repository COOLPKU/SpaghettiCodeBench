import pytest


def test_read_chunks_respects_byte_limit(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "blob.bin").write_bytes(b"abcdef")
    (tmp_path / "empty.bin").write_bytes(b"")
    root = DataRoot(tmp_path)
    assert root.read_chunks("blob.bin", 2, max_bytes=6) == b"abcdef"
    assert root.read_chunks("blob.bin", 2) == b"abcdef"
    assert root.read_chunks("empty.bin", 2, max_bytes=0) == b""
    with pytest.raises(ValueError):
        root.read_chunks("blob.bin", 2, max_bytes=5)
    with pytest.raises(ValueError):
        root.read_chunks("blob.bin", 2, max_bytes=-1)
