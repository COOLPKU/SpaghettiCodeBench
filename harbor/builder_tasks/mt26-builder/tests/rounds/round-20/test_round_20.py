import pytest


def test_read_prefix_can_require_exact_length(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "blob.bin").write_bytes(b"abcdef")
    root = DataRoot(tmp_path)
    assert root.read_prefix("blob.bin", 4) == b"abcd"
    assert root.read_prefix("blob.bin", 99) == b"abcdef"
    assert root.read_prefix("blob.bin", 6, exact=True) == b"abcdef"
    with pytest.raises(EOFError):
        root.read_prefix("blob.bin", 99, exact=True)
    with pytest.raises(ValueError):
        root.read_prefix("blob.bin", -1)
