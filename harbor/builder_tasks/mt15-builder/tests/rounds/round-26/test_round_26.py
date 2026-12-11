def test_round_26(tmp_path):
    from importtidy import organize
    output = organize('from package import alpha, beta, gamma\n', line_length=25, indent=2)
    assert output == 'from package import (\n  alpha,\n  beta,\n  gamma,\n)\n'
