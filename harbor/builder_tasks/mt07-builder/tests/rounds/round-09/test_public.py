def test_round_09_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    p=Point('a b').tag('host','x,y').field('v',2); assert p.to_line_protocol()=='a\\ b,host=x\\,y v=2i'
