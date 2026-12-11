def test_mt10_round_18(tmp_path):
    from profilerpt import render_text, make_report
    assert 'Total: 2' in render_text(make_report([{'function':'f','file':'x','line':1,'time':2}]))
