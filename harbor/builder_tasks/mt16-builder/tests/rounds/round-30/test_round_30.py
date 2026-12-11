def test_round_30(tmp_path, monkeypatch):
    from isortconfig import from_env
    config = from_env(environ={"ISORT_SKIP": "alpha, beta\n gamma"})
    assert config.skip == ("alpha", "beta", "gamma")
