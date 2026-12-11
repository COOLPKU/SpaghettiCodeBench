import pytest


def test_resolve_keeps_targets_under_root(tmp_path):
    from datashelf import DataRoot, RootEscapeError

    root = DataRoot(tmp_path)
    assert root.resolve("nested/file.txt") == tmp_path.resolve() / "nested" / "file.txt"
    assert root.resolve(".") == tmp_path.resolve()

    with pytest.raises(RootEscapeError) as error:
        root.resolve("../outside.txt")
    assert error.value.path == "../outside.txt"

    with pytest.raises(RootEscapeError):
        root.resolve(tmp_path / "absolute.txt")
