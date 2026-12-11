import pytest


def test_symlinks_are_denied_by_default(tmp_path):
    from datashelf import DataRoot, SymlinkPolicyError

    (tmp_path / "target.txt").write_text("data", encoding="utf-8")
    (tmp_path / "link.txt").symlink_to(tmp_path / "target.txt")

    root = DataRoot(tmp_path)
    assert root.resolve("target.txt") == tmp_path.resolve() / "target.txt"
    with pytest.raises(SymlinkPolicyError) as error:
        root.resolve("link.txt")
    assert error.value.path == "link.txt"

    with pytest.raises(ValueError):
        DataRoot(tmp_path, symlinks="unknown")
