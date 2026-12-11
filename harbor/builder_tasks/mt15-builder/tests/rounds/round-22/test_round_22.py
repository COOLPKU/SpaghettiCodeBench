def test_round_22(tmp_path):
    from importtidy import organize
    source = 'import os\nimport os\n'
    assert organize(source, unique=True) == 'import os\n'
    assert organize(source) == source
