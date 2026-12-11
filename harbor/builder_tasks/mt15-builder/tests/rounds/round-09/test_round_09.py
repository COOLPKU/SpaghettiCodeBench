def test_round_09(tmp_path):
    from importtidy import organize
    assert organize('from ..pkg import value\n') == 'from ..pkg import value\n'
    assert organize('from . import item\n') == 'from . import item\n'
