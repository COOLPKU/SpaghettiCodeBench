def test_mt10_round_32(tmp_path):
    from profilerpt import build_parser, make_report
    args=build_parser().parse_args(['in.json','-o','out.txt'])
    assert args.input=='in.json' and args.output=='out.txt'
