def test_round_37(tmp_path, monkeypatch):
    from isortconfig import load_config
    for name in ("pkg2", "pkg1"):
        (tmp_path / name).mkdir()
    monkeypatch.chdir(tmp_path)
    config = load_config(explicit={"src_paths": ("pkg*",)})
    assert config.src_paths == (tmp_path / "pkg1", tmp_path / "pkg2")
