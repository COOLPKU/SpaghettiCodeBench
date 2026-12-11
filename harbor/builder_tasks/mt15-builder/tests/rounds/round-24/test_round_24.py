def test_round_24(tmp_path):
    from importtidy import organize
    output = organize('import app\nimport zebra\nimport os\n', first_party=('app',), group=True)
    assert output == 'import os\n\nimport zebra\n\nimport app\n'
