def test_round_11_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    p=Point('m').field('v',1); q=p.copy().field('v',2); assert p.fields['v']==1 and q.fields['v']==2 and q is not p
