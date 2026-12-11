def test_round_06(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config
    assert load_config().force_single_line is False
    for invalid in (1, "false"):
        with pytest.raises(ValueError):
            load_config(explicit={"force_single_line": invalid})
