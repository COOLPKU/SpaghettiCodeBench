import pytest


def test_data_root_binds_existing_directory(tmp_path):
    from datashelf import DataRoot

    root = DataRoot(tmp_path)
    assert root.root == tmp_path.resolve()
    assert root.root.is_dir()

    with pytest.raises(FileNotFoundError):
        DataRoot(tmp_path / "missing")

    target = tmp_path / "file.txt"
    target.write_text("x", encoding="utf-8")
    with pytest.raises(NotADirectoryError):
        DataRoot(target)
