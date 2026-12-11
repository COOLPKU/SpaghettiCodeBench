def test_round_10_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    from datetime import datetime, timezone
    p=Point('m').field('v',1).time(datetime(1970,1,1,0,0,1,tzinfo=timezone.utc),'ms'); assert p.to_line_protocol().endswith(' 1000')
