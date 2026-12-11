import pytest


def test_iter_chunks_is_bounded_and_validated(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "blob.bin").write_bytes(b"abcdef")
    (tmp_path / "empty.bin").write_bytes(b"")
    root = DataRoot(tmp_path)
    assert list(root.iter_chunks("blob.bin", 2)) == [b"ab", b"cd", b"ef"]
    assert list(root.iter_chunks("empty.bin", 2)) == []
    with pytest.raises(ValueError):
        list(root.iter_chunks("blob.bin", 0))
    with pytest.raises(ValueError):
        list(root.iter_chunks("blob.bin", True))
