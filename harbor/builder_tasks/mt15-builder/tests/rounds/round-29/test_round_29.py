def test_round_29(tmp_path):
    from importtidy import organize_stream
    from io import StringIO
    stream = StringIO('prefix\nimport zeta\nimport alpha\n')
    stream.seek(len('prefix\n'))
    assert organize_stream(stream) == 'import alpha\nimport zeta\n'
    assert stream.read() == '' and not stream.closed
