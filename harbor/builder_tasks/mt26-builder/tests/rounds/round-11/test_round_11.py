import pytest


def test_digest_hashes_raw_bytes(tmp_path):
    import hashlib
    from datashelf import DataRoot

    (tmp_path / "data.bin").write_bytes(b"abcdef")
    root = DataRoot(tmp_path)
    assert root.digest("data.bin") == hashlib.sha256(b"abcdef").hexdigest()
    assert root.digest("data.bin", "md5") == hashlib.md5(b"abcdef").hexdigest()
    with pytest.raises(ValueError):
        root.digest("data.bin", "unknown-algorithm")
