def test_round_16_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    t=FluxTable.from_records([{'a':1,'b':2}]); q=t.select(['b','absent']); assert [c.label for c in q.columns]==['b','absent'] and q.records[0].row==[2,None]
