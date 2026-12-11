def test_round_30(tmp_path):
    from importtidy import write_organized
    from io import StringIO
    out = StringIO()
    assert write_organized('import zeta\nimport alpha\n', out) is True
    assert out.getvalue() == 'import alpha\nimport zeta\n' and not out.closed
