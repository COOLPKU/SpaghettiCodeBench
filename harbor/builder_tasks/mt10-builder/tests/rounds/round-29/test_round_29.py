def test_mt10_round_29(tmp_path):
    from profilerpt import load_report, make_report
    import json, pytest
    p=tmp_path/'r'; p.write_text(json.dumps({'frames':[{}]}))
    with pytest.raises(ValueError): load_report(p)
