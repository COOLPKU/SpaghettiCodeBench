import pytest


def test_inside_symlinks_are_followed_without_escape(tmp_path):
    from datashelf import DataRoot, RootEscapeError

    (tmp_path / "inside").mkdir()
    (tmp_path / "inside" / "target.txt").write_text("ok", encoding="utf-8")
    (tmp_path / "link.txt").symlink_to(tmp_path / "inside" / "target.txt")
    (tmp_path / "escape.txt").symlink_to(tmp_path.parent / "outside.txt")

    root = DataRoot(tmp_path, symlinks="inside")
    assert root.resolve("link.txt").read_text(encoding="utf-8") == "ok"
    with pytest.raises(RootEscapeError):
        root.resolve("escape.txt")
