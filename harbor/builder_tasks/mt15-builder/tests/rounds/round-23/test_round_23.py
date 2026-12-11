def test_round_23(tmp_path):
    from importtidy import organize
    output = organize('import app\nimport zebra\n', first_party=('app',))
    assert output == 'import zebra\nimport app\n'
