import pytest


def test_file_uri_is_an_absolute_file_url(tmp_path):
    from datashelf import DataRoot

    target = tmp_path / "space name.txt"
    target.write_text("x", encoding="utf-8")
    root = DataRoot(tmp_path)
    uri = root.file_uri("space name.txt")
    assert uri == target.as_uri()
    assert uri.startswith("file://")
    assert uri.endswith("space%20name.txt")
    with pytest.raises(FileNotFoundError):
        root.file_uri("missing.txt")
