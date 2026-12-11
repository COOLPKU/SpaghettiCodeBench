def test_mt10_round_16(tmp_path):
    from profilerpt import render_text, make_report
    assert 'main' in render_text(make_report([{'function':'main','file':'x','line':1,'time':1}]))
