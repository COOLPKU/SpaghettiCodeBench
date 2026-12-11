def test_mt10_round_30(tmp_path):
    from profilerpt import write_report, make_report
    p=write_report(tmp_path/'out.txt',make_report([]),'text')
    assert p.read_text().startswith('Profile report')
