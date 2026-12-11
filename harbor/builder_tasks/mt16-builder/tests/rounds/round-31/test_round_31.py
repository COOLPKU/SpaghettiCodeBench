def test_round_31(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config
    assert load_config(explicit={"multi_line_output": "VERTICAL_HANGING_INDENT"}).multi_line_output == 3
    assert load_config(explicit={"multi_line_output": 2}).multi_line_output == 2
    with pytest.raises(ValueError):
        load_config(explicit={"multi_line_output": "NOT_A_MODE"})
