def test_round_36(tmp_path, monkeypatch):
    from isortconfig import load_config
    monkeypatch.setenv("HOME", str(tmp_path))
    config = load_config(explicit={"src_paths": ("~/lib",)})
    assert config.src_paths == (tmp_path / "lib",)
