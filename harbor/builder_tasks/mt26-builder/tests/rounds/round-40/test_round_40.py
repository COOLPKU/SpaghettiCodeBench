import pytest


def test_build_manifest_keeps_only_identity_fields(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "data.txt").write_bytes(b"a\nb")
    (tmp_path / "empty.txt").write_bytes(b"")
    root = DataRoot(tmp_path)
    entries = root.build_manifest(["data.txt", "empty.txt"])
    assert [entry["path"] for entry in entries] == ["data.txt", "empty.txt"]
    assert set(entries[0]) == {"path", "size", "sha256"}
    assert entries[0]["size"] == 3
    assert "lines" not in entries[0]
