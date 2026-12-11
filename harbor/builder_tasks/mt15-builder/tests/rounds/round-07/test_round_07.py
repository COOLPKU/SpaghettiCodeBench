def test_round_07(tmp_path):
    from importtidy import organize
    output = organize('from zeta import item\nfrom alpha import value\n')
    assert output == 'from alpha import value\nfrom zeta import item\n'
    compile(output, '<from>', 'exec')
