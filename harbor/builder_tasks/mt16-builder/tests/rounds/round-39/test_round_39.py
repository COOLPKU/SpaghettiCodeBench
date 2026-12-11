def test_round_39(tmp_path, monkeypatch):
    import pytest
    from isortconfig import expand_profile
    assert expand_profile("black")["line_length"] == 88
    with pytest.raises(ValueError):
        expand_profile("missing")
