import pytest


def test_open_text_applies_config_encoding_and_newline(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "latin.txt").write_bytes(b"caf\xe9")
    (tmp_path / "lines.txt").write_bytes(b"a\r\nb\r\n")
    root = DataRoot(tmp_path, config={"encoding": "latin-1"})

    with root.open_text("latin.txt") as stream:
        assert stream.read() == "café"

    (tmp_path / "utf8.txt").write_text("naïve", encoding="utf-8")
    with root.open_text("utf8.txt", encoding="utf-8") as stream:
        assert stream.read() == "naïve"

    with root.open_text("lines.txt", encoding="utf-8", newline="") as stream:
        assert stream.read() == "a\r\nb\r\n"
    with root.open_text("lines.txt", encoding="utf-8") as stream:
        assert stream.read() == "a\nb\n"
