def test_round_18(tmp_path):
    from importtidy import organize
    source = 'from math import (\n    sqrt,\n    pi,\n)\n'
    output = organize(source)
    assert output == 'from math import pi, sqrt\n'
    compile(output, '<multiline>', 'exec')
