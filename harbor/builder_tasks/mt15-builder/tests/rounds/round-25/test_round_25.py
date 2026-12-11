def test_round_25(tmp_path):
    from importtidy import organize
    source = 'from package import alpha, beta, gamma\n'
    output = organize(source, line_length=25)
    assert output == 'from package import (\n    alpha,\n    beta,\n    gamma,\n)\n'
    compile(output, '<wrapped>', 'exec')
