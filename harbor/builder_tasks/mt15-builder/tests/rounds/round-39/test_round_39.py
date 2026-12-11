def test_round_39(tmp_path):
    from importtidy import organize_stream
    from io import StringIO
    import pytest
    stream = StringIO('prefix\nimport zeta\nimport alpha\n')
    stream.seek(7)
    assert organize_stream(stream, restore_position=True) == 'import alpha\nimport zeta\n'
    assert stream.tell() == 7
    bad = StringIO('import (\n')
    with pytest.raises(SyntaxError): organize_stream(bad, restore_position=True)
    assert bad.tell() == 0
