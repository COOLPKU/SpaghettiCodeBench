import pytest


def test_read_many_text_uses_configured_encoding(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "latin.txt").write_bytes(b"caf\xe9")
    root = DataRoot(tmp_path, config={"encoding": "latin-1"})
    assert root.read_many_text(["latin.txt", "latin.txt"]) == [
        ("latin.txt", "café"),
        ("latin.txt", "café"),
    ]
