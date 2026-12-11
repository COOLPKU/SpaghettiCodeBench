def test_round_28(tmp_path):
    from importtidy import diff
    output = diff('import zeta\nimport alpha\n')
    assert output.startswith('--- before.py\n+++ after.py\n')
    assert '+import alpha\n' in output and '-import alpha\n' in output
    assert diff('import alpha\n') == ''
