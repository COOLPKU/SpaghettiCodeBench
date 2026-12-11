def test_round_06(tmp_path):
    from importtidy import organize
    assert organize('import sys as s, os as o\n') == 'import os as o, sys as s\n'
