def test_round_17(tmp_path):
    from importtidy import organize
    output = organize('from math import sqrt as root, pi\n')
    assert output == 'from math import pi, sqrt as root\n'
    namespace = {}
    exec(output, namespace)
    assert namespace['root'](16) == 4 and namespace['pi'] > 3
