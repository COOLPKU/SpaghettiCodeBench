def test_round_38(tmp_path, monkeypatch):
    from isortconfig import load_config
    for name in ("srcb", "srca", "srcc"):
        (tmp_path / name).mkdir()
    monkeypatch.chdir(tmp_path)
    config = load_config(explicit={"src_paths": ("src[ab]", "srca", "missing")})
    assert config.src_paths == (tmp_path / "srca", tmp_path / "srcb", tmp_path / "missing")
