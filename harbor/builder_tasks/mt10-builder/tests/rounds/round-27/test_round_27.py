def test_mt10_round_27(tmp_path):
    from profilerpt import render, make_report
    assert render(make_report([]),'text').startswith('Profile report')
    import pytest
    with pytest.raises(ValueError): render(make_report([]),'xml')
