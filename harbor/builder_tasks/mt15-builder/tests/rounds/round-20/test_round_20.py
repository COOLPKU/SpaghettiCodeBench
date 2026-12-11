def test_round_20(tmp_path):
    from importtidy import organize
    line = 'import zeta; import alpha  # compound\n'
    source = 'import omega\nimport beta\n' + line
    assert organize(source) == 'import beta\nimport omega\n' + line
