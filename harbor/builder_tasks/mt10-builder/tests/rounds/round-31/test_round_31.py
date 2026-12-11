def test_mt10_round_31(tmp_path):
    from profilerpt import write_report, make_report
    p=write_report(tmp_path/'nested'/'out.json',make_report([]),'json')
    assert p.exists()
