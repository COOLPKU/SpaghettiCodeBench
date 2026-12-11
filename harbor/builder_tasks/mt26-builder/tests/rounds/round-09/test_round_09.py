import pytest


def test_read_text_decodes_with_policy(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "latin.txt").write_bytes(b"caf\xe9")
    root = DataRoot(tmp_path, config={"encoding": "latin-1"})
    assert root.read_text("latin.txt") == "café"

    (tmp_path / "utf8.txt").write_text("naïve", encoding="utf-8")
    assert root.read_text("utf8.txt", encoding="utf-8") == "naïve"
    with pytest.raises(UnicodeDecodeError):
        root.read_text("utf8.txt", encoding="ascii")
