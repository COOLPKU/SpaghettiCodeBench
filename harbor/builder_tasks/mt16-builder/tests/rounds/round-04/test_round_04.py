def test_round_04(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config
    for bad in (0, -1, True, "80"):
        with pytest.raises(ValueError):
            load_config(explicit={"line_length": bad})
