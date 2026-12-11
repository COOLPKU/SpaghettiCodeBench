def test_round_29(tmp_path, monkeypatch):
    import pytest
    from isortconfig import from_env
    assert from_env(environ={"ISORT_FORCE_SINGLE_LINE": "false"}).force_single_line is False
    assert from_env(environ={"ISORT_FORCE_SINGLE_LINE": "yes"}).force_single_line is True
    with pytest.raises(ValueError):
        from_env(environ={}, force_single_line="false")
