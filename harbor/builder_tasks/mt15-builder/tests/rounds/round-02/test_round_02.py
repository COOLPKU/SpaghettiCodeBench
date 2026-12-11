def test_round_02(tmp_path):
    from importtidy import organize
    assert organize('answer = 42\n') == 'answer = 42\n'
    assert organize('') == ''
