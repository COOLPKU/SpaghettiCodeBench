def test_mt10_round_17(tmp_path):
    from profilerpt import render_text, make_report
    assert 'app.py:4' in render_text(make_report([{'function':'f','file':'app.py','line':4,'time':1}]))
