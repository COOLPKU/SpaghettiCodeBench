def test_round_27(tmp_path, monkeypatch):
    import pytest
    from isortconfig import from_env
    with pytest.raises(ValueError):
        from_env(environ={"ISORT_UNKNOWN_FIELD": "1"})
