def test_round_08_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    import pytest
    with pytest.raises(ValueError): Point('').field('v',1)
    p=Point('m').field('v',1).field('v',2); assert p.fields=={'v':2}
