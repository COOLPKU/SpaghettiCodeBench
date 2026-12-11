import pytest


def test_read_many_preserves_order_and_duplicates(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "a.txt").write_bytes(b"A")
    (tmp_path / "b.txt").write_bytes(b"B")
    root = DataRoot(tmp_path)
    assert root.read_many(["a.txt", "b.txt", "a.txt"]) == [
        ("a.txt", b"A"),
        ("b.txt", b"B"),
        ("a.txt", b"A"),
    ]
    with pytest.raises(FileNotFoundError):
        root.read_many(["missing.txt"])
