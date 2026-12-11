def test_mt10_round_33(tmp_path):
    from profilerpt import build_parser, make_report
    assert build_parser().parse_args(['x','--format','json']).format=='json'
