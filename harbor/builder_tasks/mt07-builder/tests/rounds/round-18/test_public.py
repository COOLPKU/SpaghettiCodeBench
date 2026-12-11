def test_round_18_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    a=FluxTable.from_records([{'a':1}]); b=FluxTable.from_records([{'b':2}]); q=TableList([a,b]).concat_tables(); assert [c.label for c in q.columns]==['a','b'] and [r.row for r in q.records]==[[1,None],[None,2]]
