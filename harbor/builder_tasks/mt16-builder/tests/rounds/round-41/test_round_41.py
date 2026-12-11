def test_round_41(tmp_path, monkeypatch):
    from isortconfig import is_skipped, load_config
    (tmp_path / "main.py").touch()
    (tmp_path / "main.txt").touch()
    (tmp_path / "test_main.py").touch()
    monkeypatch.chdir(tmp_path)
    config = load_config(explicit={"include_glob": ("*.py",)})
    assert not is_skipped(config, tmp_path / "main.py")
    assert is_skipped(config, tmp_path / "main.txt")
    assert not is_skipped(config, tmp_path)
    guarded = load_config(explicit={"skip_glob": ("test_*",), "include_glob": ("*.py",)})
    assert is_skipped(guarded, tmp_path / "test_main.py")
