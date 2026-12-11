def test_round_05(tmp_path):
    from importtidy import organize
    output = organize('import sys as zebra\nimport os as apple\n')
    assert output == 'import os as apple\nimport sys as zebra\n'
    namespace = {}
    exec(output, namespace)
    assert namespace['apple'].name and namespace['zebra'].version
