def test_mt10_round_5(tmp_path):
    from profilerpt import validate_report
    import pytest
    with pytest.raises(ValueError): validate_report({'frames':[{'function':'f','file':'x','line':1,'time':-1}]})
