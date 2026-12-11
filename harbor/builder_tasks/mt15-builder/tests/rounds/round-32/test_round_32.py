def test_round_32(tmp_path):
    from importtidy import organize_file
    path = tmp_path / 'module.py'
    path.write_bytes(b'import zeta\nimport alpha\n')
    assert organize_file(path) is True
    assert path.read_bytes() == b'import alpha\nimport zeta\n'
    assert organize_file(path) is False
