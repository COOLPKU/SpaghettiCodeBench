def test_round_12_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    p=Point('m').tag('h','x').field('v',1); q=Point.from_dict(p.to_dict()); assert q.to_line_protocol()==p.to_line_protocol() and q.tags is not p.tags
