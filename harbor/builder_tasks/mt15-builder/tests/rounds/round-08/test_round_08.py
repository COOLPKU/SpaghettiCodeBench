def test_round_08(tmp_path):
    from importtidy import organize
    output = organize('from math import sqrt as root\n')
    namespace = {}
    exec(output, namespace)
    assert namespace['root'](9) == 3
    assert 'sqrt' not in namespace
