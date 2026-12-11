def test_round_13(tmp_path):
    from importtidy import organize
    nested = 'def f():\n    import zeta\n    import alpha\n    return 4\n'
    source = 'import zeta\nimport alpha\n' + nested
    assert organize(source) == 'import alpha\nimport zeta\n' + nested
