def test_round_33(tmp_path, monkeypatch):
    from isortconfig import discover_config
    (tmp_path / "pyproject.toml").write_text("[tool.isort]\nline_length = 94\n", encoding="utf-8")
    child = tmp_path / "pkg"
    child.mkdir()
    assert discover_config(child, depth=1) is None
    assert discover_config(child, depth=2).line_length == 94
