def test_round_19_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    t=FluxTable.from_records([{'host':'a','v':1},{'host':'b','v':2},{'host':'a','v':3}]); groups=t.group_by(['host']); assert [g.records[0]['host'] for g in groups]==['a','b'] and [len(g.records) for g in groups]==[2,1]
