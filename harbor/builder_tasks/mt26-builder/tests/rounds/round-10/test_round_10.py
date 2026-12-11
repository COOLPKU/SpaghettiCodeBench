import pytest


def test_metadata_describes_files_and_directories(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "nested").mkdir()
    (tmp_path / "data.bin").write_bytes(b"abcdef")
    root = DataRoot(tmp_path)

    assert root.metadata("data.bin") == {"path": "data.bin", "size": 6, "kind": "file"}
    assert root.metadata("nested") == {"path": "nested", "size": None, "kind": "directory"}
    with pytest.raises(FileNotFoundError):
        root.metadata("missing")
