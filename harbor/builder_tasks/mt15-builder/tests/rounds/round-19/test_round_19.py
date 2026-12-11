def test_round_19(tmp_path):
    from importtidy import organize
    commented = 'from pkg import (\n    zeta,  # important\n    alpha,\n)\n'
    source = 'import zeta\nimport alpha\n' + commented + 'import omega\nimport beta\n'
    assert organize(source) == 'import alpha\nimport zeta\n' + commented + 'import beta\nimport omega\n'
