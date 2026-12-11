def test_round_15_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    t=FluxTable.from_records([{'a':1},{'b':2,'a':3}]); assert [c.label for c in t.columns]==['a','b'] and [r.row for r in t.records]==[[1,None],[3,2]]
