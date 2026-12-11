def test_round_41(tmp_path):
    from importtidy import read_organized
    path = tmp_path / 'latin.py'
    path.write_bytes('# café\nimport zeta\nimport alpha\n'.encode('latin-1'))
    output = read_organized(path, encoding='latin-1')
    assert output == '# café\nimport alpha\nimport zeta\n'
    assert path.read_bytes().decode('latin-1').startswith('# café')
