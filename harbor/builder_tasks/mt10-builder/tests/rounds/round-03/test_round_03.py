def test_mt10_round_3(tmp_path):
    from profilerpt import validate_report
    import pytest
    with pytest.raises(ValueError): validate_report({'frames':[{'function':'f'}]})
