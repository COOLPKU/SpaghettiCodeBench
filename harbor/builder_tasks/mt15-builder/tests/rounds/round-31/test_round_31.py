def test_round_31(tmp_path):
    from importtidy import read_organized
    path = tmp_path / 'module.py'
    path.write_bytes(b'import zeta\nimport alpha\n')
    assert read_organized(path) == 'import alpha\nimport zeta\n'
    assert path.read_bytes() == b'import zeta\nimport alpha\n'
