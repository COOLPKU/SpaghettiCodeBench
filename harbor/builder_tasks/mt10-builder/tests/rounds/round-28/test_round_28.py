def test_mt10_round_28(tmp_path):
    from profilerpt import load_report, make_report
    import json
    p=tmp_path/'r.json'; p.write_text(json.dumps({'frames':[]}))
    assert load_report(p)=={'frames':[]}
