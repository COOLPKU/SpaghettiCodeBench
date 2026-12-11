def test_round_17_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    t=FluxTable.from_records([{'v':1},{'v':2},{'v':3}]); q=t.filter_records(lambda r:r['v']>1); assert [r['v'] for r in q.records]==[2,3] and len(t.records)==3
