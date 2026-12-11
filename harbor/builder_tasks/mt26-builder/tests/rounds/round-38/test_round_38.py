import pytest


def test_file_summary_reports_size_digest_and_lines(tmp_path):
    import hashlib
    from datashelf import DataRoot

    (tmp_path / "data.txt").write_bytes(b"a\nb")
    (tmp_path / "empty.txt").write_bytes(b"")
    root = DataRoot(tmp_path)
    assert root.file_summary("data.txt") == {
        "path": "data.txt",
        "size": 3,
        "sha256": hashlib.sha256(b"a\nb").hexdigest(),
        "lines": 2,
    }
    assert root.file_summary("empty.txt")["lines"] == 0
