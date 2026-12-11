import pytest


def test_verify_manifest_reports_changed_and_missing_paths(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "a.txt").write_bytes(b"a")
    (tmp_path / "b.txt").write_bytes(b"b")
    root = DataRoot(tmp_path)
    manifest = root.build_manifest(["a.txt", "b.txt"])
    assert root.verify_manifest(manifest) == []

    assert root.verify_manifest([
        {"path": "a.txt", "size": 99, "sha256": manifest[0]["sha256"]}
    ]) == ["a.txt"]
    assert root.verify_manifest([
        {"path": "a.txt", "size": 1, "sha256": "0" * 64}
    ]) == ["a.txt"]

    (tmp_path / "a.txt").unlink()
    assert root.verify_manifest(manifest) == ["a.txt"]
