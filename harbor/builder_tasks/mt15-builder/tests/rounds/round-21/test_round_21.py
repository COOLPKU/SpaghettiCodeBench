def test_round_21(tmp_path):
    from importtidy import organize
    source = 'import zeta\nimport beta\nfrom pkg import *\nimport omega\nimport alpha\n'
    assert organize(source) == 'import beta\nimport zeta\nfrom pkg import *\nimport alpha\nimport omega\n'
